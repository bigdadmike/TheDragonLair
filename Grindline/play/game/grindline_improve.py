"""GRINDLINE 0.7.11: Make It Yours. Property improvements, signature builds and stop-in visits.

Design: GRINDLINE_property_improvements_and_Gandor_pass_v2.md (Gandor's seat, approved by Michael Dec 20).
Numbers: Clock's grindline_property_improvements.json (GEM-217, GEM-224). Words: Quill's
grindline_property_improvements_text.json (GEM-218) where it has them, plain placeholders elsewhere.

- Level 2 is a fork, not a stack: Nice Place, Villa (not Southside, one per seat) or Bed & Breakfast.
- Add-ons, one per family per lot (storefront, green, roof, gate): Corner Cafe, Corner Shop, Community Garden, Mural,
  Solar Roof, Rooftop Deck, Security Gate. Each raises the lot's rent and Sunday income; the side effect is the choice.
- Stop in: once a week, a seat that walks past or lands on an improved lot may stop in, pay its rent (none on your own
  lot) and take one event. Walking past never costs anything unless you choose to stop.
- The bank pays footfall and B&B guests, never the rivals. Caps keep property Joy and Clout small.

The Property engine calls this through `prop.ext` hooks (rent_add, income, upkeep, repairs, value, menus, walk, land,
Sunday). Nothing here runs when the data file is missing.
"""
import json
import os

import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules
import grindline_seasons083 as SE
import grindline_council088 as CO
import grindline_city091 as CI

HERE = os.path.dirname(os.path.abspath(__file__))
FAMILY_ORDER = ("storefront", "green", "roof", "gate")


def money(n):
    n = int(round(n))
    return f"-${abs(n):,}" if n < 0 else f"${n:,}"


def load(here=None):
    here = here or HERE
    try:
        with open(os.path.join(here, "grindline_property_improvements.json"), encoding="utf-8") as fh:
            doc = json.load(fh)
    except Exception:
        return None
    try:
        with open(os.path.join(here, "grindline_property_improvements_text.json"), encoding="utf-8") as fh:
            doc["_text"] = json.load(fh)
    except Exception:
        doc["_text"] = {}
    return doc


PLAIN_VISIT = {
    "cafe": "Sit-down coffee",
    "corner_shop": "Browse the shop (20% off one item)",
    "community_garden": "Picnic in the garden",
    "mural": "Photo at the mural",
    "solar_roof": "Charge up under the panels",
    "rooftop_deck": "Sunset on the deck",
    "villa": "Party at the Villa",
    "bnb": "Stay the night",
    "nice_place": "Neighborly tea",
}


class Improvements:
    def __init__(self, prop, doc):
        self.p = prop
        self.doc = doc or {}
        self.rules = dict(self.doc.get("rules") or {})
        self.sig = {s["id"]: s for s in self.doc.get("signature_builds") or []}
        self.add = {a["id"]: a for a in self.doc.get("improvements") or []}
        self.visits = dict(self.doc.get("visits") or {})
        self.ties = dict(self.doc.get("role_ties") or {})
        self.text = self.doc.get("_text") or {}
        self.built = {}            # lot id -> signature id (level 2 only)
        self.addons = {}           # lot id -> [add-on ids]
        self.addon_week = {}       # id(seat) -> week of the last add-on build
        self.passed = {}           # id(seat) -> [lot ids walked past this week]
        self.stopped = {}          # id(seat) -> week of the last stop-in
        self.once = set()          # (act, lot id, visitor name, kind) for once-per-act visit events
        self.footfall = {}         # lot id -> $ this week
        self.guests = {}           # lot id -> guests this week (B&B)
        self.joy_week = {}         # id(seat) -> property Joy given this week
        self.clout_act = {}        # (id(seat), act) -> property Clout given this act
        self.sundays = {}          # id(seat) -> Sundays owned with a mural, for "every second Sunday"
        self.log = []

    # ------------------------------------------------------------------ names
    def name(self, aid):
        t = (self.text.get("improvements") or {}).get(aid) or {}
        if t.get("name"):
            return t["name"]
        c = ((self.text.get("signature_builds") or {}).get("cards") or {}).get(aid) or {}
        if c.get("name"):
            return c["name"]
        return aid.replace("_", " ").title()

    def pitch(self, aid):
        t = (self.text.get("improvements") or {}).get(aid) or {}
        c = ((self.text.get("signature_builds") or {}).get("cards") or {}).get(aid) or {}
        return t.get("pitch") or c.get("tagline") or ""

    def _act(self):
        w = int(getattr(self.p, "week", 1) or 1)
        return 1 + (max(1, w) - 1) // 9

    def dmul(self, lot, key="district_cost_mult"):
        return float((self.rules.get(key) or {}).get(lot.get("district"), 1.0))

    # ------------------------------------------------------------------ what a lot holds
    def lot_addons(self, lot):
        return list(self.addons.get(lot["id"], []))

    def slots(self, lot):
        lv = int(self.p.level.get(lot["id"], 0))
        if lv >= 2:
            return int((self.sig.get(self.built.get(lot["id"], "nice_place")) or {}).get("slots", 3))
        return int((self.rules.get("slots_by_level") or {}).get(str(lv), 1))

    def addon_cost(self, lot, aid):
        a = self.add.get(aid) or {}
        return int(round(float(a.get("cost", 0)) * self.dmul(lot) * self.p.infl()))

    def addon_block(self, seat, lot, aid):
        a = self.add.get(aid)
        if a is None:
            return "Not an add-on"
        if self.p.owner.get(lot["id"]) is not seat:
            return "Not yours"
        lv = int(self.p.level.get(lot["id"], 0))
        have = self.lot_addons(lot)
        if aid in have:
            return "Already built"
        if self.rules.get("one_per_family", True) and any((self.add.get(h) or {}).get("family") == a.get("family") for h in have):
            return "One of this kind per lot"
        if lv == 0 and not a.get("lot_ok"):
            return "Needs a building first"
        if len(have) >= self.slots(lot):
            return "No free slot"
        if self.addon_week.get(id(seat)) == self.p.week:
            return "One add-on a week"
        if seat.cash < self.addon_cost(lot, aid):
            return "Not enough cash"
        return None

    def build_addon(self, seat, lot, aid):
        if self.addon_block(seat, lot, aid):
            return False
        cost = self.addon_cost(lot, aid)
        seat.cash -= cost
        self.addons.setdefault(lot["id"], []).append(aid)
        self.addon_week[id(seat)] = self.p.week
        self.p.L(seat)["bought"] += cost
        t = (self.text.get("improvements") or {}).get(aid) or {}
        line = str(t.get("built_ticker") or "{owner} built a {name} at {lot}.")
        line = line.replace("{owner}", self.p._who(seat)).replace("{lot}", self.p.lot_name(lot)).replace("{name}", self.name(aid))
        self.p.log.append((self.p.week, line))
        self.p._record(seat, {"type": "property", "kind": "addon", "lot": lot["id"], "addon": aid, "amount": cost,
                              "caption": line})
        return True

    def sell_addon(self, seat, lot, aid):
        if self.p.owner.get(lot["id"]) is not seat or aid not in self.lot_addons(lot):
            return 0
        v = int(round(self.addon_cost(lot, aid) * float(self.rules.get("sell_add_on_pct_of_cost", 0.5))))
        self.addons[lot["id"]].remove(aid)
        seat.cash += v
        self.p._record(seat, {"type": "property", "kind": "addon_sold", "lot": lot["id"], "addon": aid, "amount": v,
                              "caption": f"{self.p._who(seat)} sold the {self.name(aid)} at {self.p.lot_name(lot)} for {money(v)}."})
        return v

    def clear_lot(self, lot):
        self.addons.pop(lot["id"], None)
        self.built.pop(lot["id"], None)

    def has(self, lot, aid):
        return aid in self.addons.get(lot["id"], []) or self.built.get(lot["id"]) == aid

    def improved(self, lot):
        return bool(self.addons.get(lot["id"])) or lot["id"] in self.built

    # ------------------------------------------------------------------ the lot window (Property._lot_menu "own")
    def art_path(self, key):
        """0.7.11: Prism's standee for an add-on or signature build, as a path the card window can load."""
        f = (self.doc.get("art") or {}).get(key)
        return f"art/standees/{f}" if f else None

    def _build_choices(self, seat, lot):
        out = []
        have = self.lot_addons(lot)
        for aid, a in self.add.items():
            if aid in have or any((self.add.get(h) or {}).get("family") == a.get("family") for h in have):
                continue
            why = self.addon_block(seat, lot, aid)
            cost = self.addon_cost(lot, aid)
            inc = int(round(float(a.get("income_add", 0)) * self.dmul(lot, "district_income_mult")))
            out.append({"key": f"a:{aid}", "label": self.name(aid),
                        "button_label": f"{self.name(aid)} · {money(cost)}", "cost": money(cost),
                        "effect": f"Rent +{money(a.get('rent_add', 0))}" + chr(10) + f"Sundays +{money(inc)}",
                        "detail": self.pitch(aid), "art": self.art_path(aid),
                        "disabled": bool(why), "disabled_reason": why, "category": "addon"})
        return out

    def addon_options(self, seat, lot):
        """Two buttons in the lot window: Build an add-on (opens the add-on cards) and Sell an add-on."""
        have = self.lot_addons(lot)
        free = max(0, self.slots(lot) - len(have))
        choices = self._build_choices(seat, lot)
        why = None
        if not free:
            why = "No free slot"
        elif not choices:
            why = "Nothing left to build here"
        elif self.addon_week.get(id(seat)) == self.p.week:
            why = "One add-on a week"
        built = ", ".join(self.name(a) for a in have) or "none yet"
        opts = [{"key": "a", "label": f"Build an add-on ({free} free slot{'s' if free != 1 else ''}; built: {built})",
                 "button_label": f"Build an add-on · {free} free", "disabled": bool(why), "disabled_reason": why,
                 "category": "addon"}]
        if have:
            opts.append({"key": "x", "label": "Sell an add-on (half what it cost)", "button_label": "Sell an add-on",
                         "disabled": False, "disabled_reason": None, "category": "sell_addon"})
        return opts

    def addon_window(self, seat, lot, selling=False):
        if selling:
            opts = []
            for aid in self.lot_addons(lot):
                v = int(round(self.addon_cost(lot, aid) * float(self.rules.get("sell_add_on_pct_of_cost", 0.5))))
                opts.append({"key": f"x:{aid}", "label": f"Sell the {self.name(aid)}", "cost": f"+{money(v)}",
                             "effect": "Half of what it cost comes back.",
                             "button_label": f"Sell {self.name(aid)} · +{money(v)}", "art": self.art_path(aid),
                             "disabled": False, "disabled_reason": None})
            title, sub = "Sell an add-on", f"Half of what it cost comes back. The lot keeps everything else."
        else:
            opts = self._build_choices(seat, lot)
            title = "Build an add-on"
            sub = (f"{self.p.lot_name(lot)} ({lot.get('district')}). One of each kind per lot; one add-on a week. "
                   f"Every add-on raises the rent and the Sunday income.")
        opts.append({"key": "", "label": "Back", "button_label": "Back", "disabled": False, "disabled_reason": None,
                     "category": "leave"})
        menu = {"id": "property_addons", "title": title, "subtitle": sub, "input_mode": "buttons", "lot_id": lot["id"],
                "options": opts}
        # 0.7.11: plain number keys on the buttons ("[1] Community Garden"), mapped back to the add-on id
        keymap = {}
        n = 0
        for o in opts:
            if o["key"]:
                n += 1
                keymap[str(n)] = o["key"]
                o["key"] = str(n)
        if self.p._live(seat):
            self.p.say(f" {title}: {sub}")
        a = str(self.p._ask(menu, " Which? ") or "").strip()
        if a in keymap:
            a = keymap[a]
        elif a and ":" not in a:
            a = ("x:" if selling else "a:") + a       # the text game can type just the id
        return self.answer_addon(seat, lot, a) if a else "walked on"

    def answer_addon(self, seat, lot, a):
        kind, _, aid = str(a).partition(":")
        if kind == "a" and not aid:
            return self.addon_window(seat, lot, selling=False)
        if kind == "x" and not aid:
            return self.addon_window(seat, lot, selling=True)
        if kind == "a" and self.build_addon(seat, lot, aid):
            if self.p._live(seat):
                self.p.say(f" You built a {self.name(aid)} at {self.p.lot_name(lot)}.")
            return "built"
        if kind == "x" and self.sell_addon(seat, lot, aid):
            return "sold add-on"
        return "walked on"

    # ------------------------------------------------------------------ signature build (level 2)
    def signature_options(self, seat, lot):
        out = []
        for sid, s in self.sig.items():
            why = None
            ds = s.get("districts", "all")
            if ds != "all" and lot.get("district") not in ds:
                why = f"Not in {lot.get('district')}"
            elif s.get("max_per_seat") and sum(1 for lid, b in self.built.items()
                                               if b == sid and self.p.owner.get(lid) is seat) >= int(s["max_per_seat"]):
                why = "One per player"
            out.append((sid, s, why))
        return out

    def signature_mult(self, sid):
        return float((self.sig.get(sid) or {}).get("cost_mult_of_level2", 1.0))

    def choose_signature(self, seat, lot, base_cost):
        """Asked when a lot goes to level 2. Returns the id picked (Nice Place if the window is left)."""
        opts = self.signature_options(seat, lot)
        if not self.p._live(seat):
            ok = [(sid, s) for sid, s, why in opts if not why and seat.cash >= base_cost * self.signature_mult(sid)]
            ids = [sid for sid, _ in ok]
            want = "nice_place"
            if "villa" in ids and seat.cash >= base_cost * self.signature_mult("villa") + 600:
                want = "villa"
            elif "bnb" in ids and self.p.rng.random() < 0.4:
                want = "bnb"
            return want if want in ids else (ids[0] if ids else "nice_place")
        menu = self.signature_menu(seat, lot, base_cost)
        a = self.p._ask(menu, " Build which? ")
        for k, (sid, s, why) in enumerate(opts, 1):
            if a == str(k) and not menu["options"][k - 1]["disabled"]:
                return sid
        return "nice_place"

    def signature_menu(self, seat, lot, base_cost):
        opts = self.signature_options(seat, lot)
        cards = ((self.text.get("signature_builds") or {}).get("cards") or {})
        menu_opts = []
        for k, (sid, s, why) in enumerate(opts, 1):
            cost = int(round(base_cost * self.signature_mult(sid)))
            if not why and seat.cash < cost:
                why = "Not enough cash"
            c = cards.get(sid) or {}
            menu_opts.append({"key": str(k), "label": self.name(sid),
                              "button_label": f"{self.name(sid)} · {money(cost)}",
                              "effect": c.get("tagline", ""), "detail": self._sig_line(lot, sid),
                              "art": self.art_path(sid), "disabled": bool(why),
                              "cost": money(cost),
                              "disabled_reason": why})
        title = (self.text.get("signature_builds") or {}).get("window_title") or "What does it become?"
        menu = {"id": "property_signature", "title": title, "lot_id": lot["id"],
                "subtitle": str((self.text.get("signature_builds") or {}).get("window_subtitle")
                                or "{lot} is ready for its big build. Pick one; changing later costs a rebuild.")
                .replace("{lot}", self.p.lot_name(lot)),
                "input_mode": "buttons", "options": menu_opts}
        return menu

    def _sig_line(self, lot, sid):
        s = self.sig.get(sid) or {}
        bits = [f"{s.get('slots', 3)} add-on slots", f"Upkeep {money(s.get('upkeep', 18))} a week"]
        if s.get("income_mult", 1.0) != 1.0:
            bits.append(f"Tenant income x{s['income_mult']}")
        if s.get("rent_add"):
            bits.append(f"Rent +{money(s['rent_add'])}")
        sp = s.get("special") or {}
        if sp.get("clout_on_build"):
            bits.append(f"+{sp['clout_on_build']} Clout now")
        if sp.get("guest_rate"):
            bits.append(f"Guests pay {money((sp['guest_rate'] or {}).get(lot.get('district'), 14))} a night")
        return chr(10).join(bits)

    def on_level2(self, seat, lot, sid):
        self.built[lot["id"]] = sid
        sp = (self.sig.get(sid) or {}).get("special") or {}
        if sp.get("clout_on_build"):
            self._clout(seat, int(sp["clout_on_build"]))

    # ------------------------------------------------------------------ money hooks
    def rent_add(self, lot):
        add = sum(int((self.add.get(a) or {}).get("rent_add", 0)) for a in self.addons.get(lot["id"], []))
        s = self.sig.get(self.built.get(lot["id"])) or {}
        return add + int(s.get("rent_add", 0))

    def income_for(self, lot, base):
        """Sunday tenant income for one lot, after the signature build and add-ons."""
        s = self.sig.get(self.built.get(lot["id"])) or {}
        inc = float(base) * float(s.get("income_mult", 1.0))
        inc += sum(float((self.add.get(a) or {}).get("income_add", 0)) for a in self.addons.get(lot["id"], [])) \
            * self.dmul(lot, "district_income_mult")
        _se = SE.on()
        if _se is not None:                               # 0.8.3: summer cafes, autumn roofs and murals
            inc += sum(_se.addon_income(a, (self.add.get(a) or {}).get("income_add", 0)) for a in self.addons.get(lot["id"], []))
            if self.built.get(lot["id"]) == "bnb":
                inc += _se.addon_income("bnb", 0)
        if CO.on() is not None:                           # 0.8.8: Small Business Saturday
            inc += sum(CO.on().footfall(a) for a in self.addons.get(lot["id"], [])) + (CO.on().footfall("bnb") if self.built.get(lot["id"]) == "bnb" else 0)
        _ci = CI.on()
        if _ci is not None:                               # 0.9.1: the year's theme in Endless, and Block Partners
            inc += sum(float((self.add.get(a) or {}).get("income_add", 0)) * _ci.addon_mult(a) for a in self.addons.get(lot["id"], [])) \
                * self.dmul(lot, "district_income_mult") + _ci.footfall(lot)
        # Community Garden aura: every owned lot in the district (anyone's) gets a little more, capped in stacks
        gardens = sum(1 for l in self.p.lots if l.get("district") == lot.get("district") and self.p.owner.get(l["id"])
                      and "community_garden" in self.addons.get(l["id"], []))
        if gardens:
            g = (self.add.get("community_garden") or {}).get("effects") or {}
            inc += float(g.get("district_income_add_all_owners", 4)) * min(gardens, int(g.get("district_aura_max_stacks", 2)))
        return inc * self.p.infl()

    def upkeep_for(self, lot, base):
        s = self.sig.get(self.built.get(lot["id"]))
        up = float(s.get("upkeep", base)) if s else float(base)
        up += sum(CO.on().addon_upkeep(a, (self.add.get(a) or {}).get("upkeep", 0), str((self.add.get(a) or {}).get("family")) == "storefront") if CO.on() is not None
                  else float((self.add.get(a) or {}).get("upkeep", 0)) for a in self.addons.get(lot["id"], []))
        if "solar_roof" in self.addons.get(lot["id"], []):
            up *= float(((self.add.get("solar_roof") or {}).get("effects") or {}).get("lot_upkeep_mult", 0.5))
        return up * (CI.on().lot_infl(lot, self.p.infl()) if CI.on() is not None else self.p.infl())

    def repair_mult(self, lot):
        m = 1.0
        s = self.sig.get(self.built.get(lot["id"]))
        if s and s.get("repair_chance") and self.p.rules.get("repairs"):
            base = list((self.p.rules["repairs"].get("weekly_chance_per_lot_by_level") or [0, 0, 0.11])) + [0.11]
            if float(base[2]):
                m *= float(s["repair_chance"]) / float(base[2])
        if "solar_roof" in self.addons.get(lot["id"], []):
            m *= float(((self.add.get("solar_roof") or {}).get("effects") or {}).get("lot_repair_chance_mult", 0.6))
        return m

    def repair_blocked(self, lot, event_id):
        for a in self.addons.get(lot["id"], []):
            eff = (self.add.get(a) or {}).get("effects") or {}
            if event_id in (eff.get("blocks_repairs") or []):
                return True
            if int(self.p.level.get(lot["id"], 0)) == 0 and event_id in (eff.get("empty_lot_blocks_repairs") or []):
                return True
        return False

    def value_add(self, lot):
        pct = float(self.rules.get("add_on_networth_pct_of_cost", 0.5))
        return sum(self.addon_cost(lot, a) for a in self.addons.get(lot["id"], [])) * pct

    def is_gated(self, sq):
        lot = self.p.by_front.get(int(sq)) if hasattr(self.p, "by_front") else None
        return bool(lot is not None and "security_gate" in self.addons.get(lot["id"], []))

    def tax_lots(self, seat):
        """Villa counts as 2 lots for the Tax Collector."""
        n = 0
        for l in self.p.lots_of(seat):
            n += int(((self.sig.get(self.built.get(l["id"])) or {}).get("special") or {}).get("tax_collector_counts_as_lots", 1))
        return n

    # ------------------------------------------------------------------ Joy / Clout with the caps
    def _joy(self, seat, n):
        cap = int((self.rules.get("caps") or {}).get("property_joy_per_week", 3))
        k = (id(seat), self.p.week)
        give = max(0, min(n, cap - self.joy_week.get(k, 0)))
        if give:
            seat.bonus_joy = max(-25, min(25, getattr(seat, "bonus_joy", 0) + give))
            self.joy_week[k] = self.joy_week.get(k, 0) + give
        return give

    def _clout(self, seat, n):
        cap = int((self.rules.get("caps") or {}).get("property_clout_per_act", 3))
        k = (id(seat), self._act())
        give = max(0, min(n, cap - self.clout_act.get(k, 0)))
        if give:
            seat.standing = max(0, min(30, getattr(seat, "standing", 0) + give))
            self.clout_act[k] = self.clout_act.get(k, 0) + give
        return give

    # ------------------------------------------------------------------ the walk: footfall and passing lots
    def note_pass(self, seat, squares):
        for sq in squares:
            lot = self.p.by_front.get(int(sq)) if hasattr(self.p, "by_front") else None
            if lot is None:
                continue
            own = self.p.owner.get(lot["id"])
            if self.improved(lot):
                self.passed.setdefault(id(seat), []).append(lot["id"])
            if own is None or own is seat:
                continue
            # footfall: the bank pays a storefront's owner for each rival walking past (capped per lot per week)
            for a in self.addons.get(lot["id"], []):
                ff = ((self.add.get(a) or {}).get("effects") or {}).get("footfall_per_rival_pass")
                if ff:
                    cap = int((self.rules.get("caps") or {}).get("footfall_per_lot_per_week", 20))
                    give = max(0, min(int(ff), cap - self.footfall.get(lot["id"], 0)))
                    if give:
                        own.cash += give
                        self.footfall[lot["id"]] = self.footfall.get(lot["id"], 0) + give
            if self.built.get(lot["id"]) == "bnb":
                self.guests[lot["id"]] = self.guests.get(lot["id"], 0) + 1

    # ------------------------------------------------------------------ stop in
    def visit_events(self, lot):
        ev = []
        for a in list(self.addons.get(lot["id"], [])) + ([self.built[lot["id"]]] if lot["id"] in self.built else []):
            e = (self.visits.get("events") or {}).get(a)
            if e and e.get("event", "x") is not None:
                ev.append((a, e))
        return ev

    def _ev_block(self, seat, lot, kind, e, hours_left):
        own = self.p.owner.get(lot["id"]) is seat
        h = self._hours(e, own)
        if hours_left is not None and h > hours_left:
            return f"Needs {h}h"
        if e.get("once_per_lot_per_act_per_visitor") and (self._act(), lot["id"], self.p._who(seat), kind) in self.once:
            return "Once an act"
        if e.get("pay_owner") and not own and seat.cash < int(e["pay_owner"]):
            return "Not enough cash"
        return None

    def _hours(self, e, own):
        h = int(e.get("hours", 0) or 0)
        if own:
            mult = float((self.visits.get("stop_in") or {}).get("own_lot_hours_mult", 0.5))
            h = -(-int(h * mult * 10) // 10)            # round up
        return h

    def stop_in(self, seat, lot, players=None, ctx=None, landed=False, hours_left=None):
        """Offer one stop-in event at this lot. Returns hours spent. Rent on landing is paid by Property already."""
        if self.stopped.get(id(seat)) == self.p.week:
            return 0
        evs = self.visit_events(lot)
        if not evs:
            return 0
        own = self.p.owner.get(lot["id"]) is seat
        live = self.p._live(seat)
        choices = []
        for kind, e in evs:
            choices.append((kind, e, self._ev_block(seat, lot, kind, e, hours_left)))
        if live:
            opts = []
            for k, (kind, e, why) in enumerate(choices, 1):
                h = self._hours(e, own)
                bits = [f"Takes {h}h" if h else "Takes no time"]
                if e.get("joy"):
                    bits.append(f"+{e['joy']} Joy")
                if e.get("clout"):
                    bits.append(f"+{e['clout']} Clout")
                if e.get("burnout_clear"):
                    bits.append("clears a Burnout")
                if e.get("draw"):
                    bits.append(f"draw {e['draw']}")
                if e.get("pay_owner") and not own:
                    bits.append(f"Pay the owner {money(e['pay_owner'])}")
                if kind == "corner_shop":
                    bits.append("one item 20% off")
                bits = [b[:1].upper() + b[1:] for b in bits]
                opts.append({"key": str(k), "label": PLAIN_VISIT.get(kind, self.name(kind)),
                             "button_label": f"{PLAIN_VISIT.get(kind, self.name(kind))} ({', '.join(bits)})",
                             "effect": chr(10).join(bits), "art": self.art_path(kind),
                             "disabled": bool(why), "disabled_reason": why})
            opts.append({"key": "", "label": "Wave and walk on", "button_label": "Wave and walk on", "disabled": False,
                         "disabled_reason": None, "category": "leave"})
            rent_note = "" if (own or landed) else f" Stopping in means paying the rent, {money(self.p.rent_for(lot, seat, players, ctx)[0])}."      # hand play, week 17: it named no sum
            menu = {"id": "property_visit", "title": f"Stop in at {self.p.lot_name(lot)}?", "lot_id": lot["id"],
                    "subtitle": ("Your own place: no rent, half the hours." if own else
                                 f"{self.p._who(self.p.owner.get(lot['id']))}'s place.{rent_note}"),
                    "input_mode": "buttons", "options": opts}
            a = self.p._ask(menu, " Stop in? ")
            pick = None
            for k, (kind, e, why) in enumerate(choices, 1):
                if a == str(k) and not why:
                    pick = (kind, e)
        else:
            pick = self._bot_pick(seat, choices)
        if pick is None:
            return 0
        kind, e = pick
        if not own and not landed:
            self.p.pay_rent(seat, lot, players, ctx)          # stopping in off a walk-past pays the rent by choice
        return self._do_event(seat, lot, kind, e, own)

    def _bot_pick(self, seat, choices):
        ok = {kind: (kind, e) for kind, e, why in choices if not why}
        if not ok:
            return None
        vb = self.visits.get("bots") or {}
        burn = 0
        try:
            burn = int(seat.count_burnout_hangry()) if hasattr(seat, "count_burnout_hangry") else 0
        except Exception:
            burn = 0
        prefs = []
        if burn >= int((vb.get("burnout_at_least") or {}).get("n", 3)):
            prefs += (vb.get("burnout_at_least") or {}).get("prefer", [])
        if len(getattr(seat, "hand", []) or []) <= 3:
            prefs += vb.get("hand_short", [])
        if self.p.rng.random() < 0.35:
            prefs += (vb.get("joy_below") or {}).get("prefer", [])
        for k in prefs:
            if k in ok:
                return ok[k]
        return None

    def _do_event(self, seat, lot, kind, e, own):
        owner = self.p.owner.get(lot["id"])
        bits = []
        h = self._hours(e, own)
        if e.get("joy"):
            j = int(e["joy"]) + int(((self.ties.get(getattr(seat, "path_id", "")) or {}).get(kind) or {}).get("visit_joy_add", 0))
            seat.bonus_joy = max(-25, min(25, getattr(seat, "bonus_joy", 0) + j))
            bits.append(f"+{j} Joy")
        if e.get("clout"):
            seat.standing = max(0, min(30, getattr(seat, "standing", 0) + int(e["clout"])))
            bits.append(f"+{e['clout']} Clout")
        if e.get("burnout_clear"):
            gone = self._clear_burnout(seat, int(e["burnout_clear"]))
            if gone:
                bits.append("a Burnout cleared")
        if e.get("draw"):
            n0 = len(seat.hand)
            for _ in range(int(e["draw"])):
                if seat.deck:
                    seat.hand.append(seat.deck.pop())
            if len(seat.hand) > n0:
                bits.append(f"drew {len(seat.hand) - n0}")
        if e.get("pay_owner") and not own:
            seat.cash -= int(e["pay_owner"])
            if owner is not None:
                owner.cash += int(e["pay_owner"])
            bits.append(f"paid {money(e['pay_owner'])}")
        if e.get("ends_grudge_with_owner") and owner is not None and not own:
            if RL.on() is not None and (RL.on().end_grudge(seat, owner) or RL.on().end_grudge(owner, seat)):
                bits.append("the grudge is over")
            g = getattr(seat, "grudges", None)
            if isinstance(g, dict) and g.pop(getattr(owner, "name", None), None) is not None:
                bits.append("the grudge is over")
        if kind == "corner_shop":
            bits.append(self._shop_discount(seat, owner, e, own))
        if e.get("once_per_lot_per_act_per_visitor"):
            self.once.add((self._act(), lot["id"], self.p._who(seat), kind))
        if owner is not None and not own:
            bonus = int((self.visits.get("stop_in") or {}).get("owner_bank_bonus_per_visit", 5))
            owner.cash += bonus
        self.stopped[id(seat)] = self.p.week
        line = f"{self.p._who(seat)} stopped in at {self.p.lot_name(lot)}: {PLAIN_VISIT.get(kind, kind)}" + \
            (f" ({', '.join(b for b in bits if b)})." if bits else ".")
        self.p.log.append((self.p.week, line))
        self.p._record(seat, {"type": "property", "kind": "visit", "lot": lot["id"], "event": kind, "hours": -h,
                              "caption": line})
        if kind == "corner_shop" and RL.on() is not None:
            RL.on().shop_tickets(seat, lot)               # 0.7.17: the shop sells Weekly Draw tickets
        if self.p._live(seat):
            self.p.say(" " + line)
            sc = self._visit_text(kind, "scene_lines", seat=seat, owner=owner, lot=lot, e=e, h=h)
            if sc:
                self.p.say("   " + sc)                 # 0.7.12: Quill's scene line (GEM-225)
        tk = self._visit_text(kind, "ticker_lines", seat=seat, owner=owner, lot=lot, e=e, h=h)
        if tk and not own:
            self.p.log.append((self.p.week, tk))
        return -h

    def _visit_text(self, kind, key, seat=None, owner=None, lot=None, e=None, h=0):
        """0.7.12: one of Quill's visit lines (grindline_visits_lottery_text.json), filled in, or None."""
        vt = getattr(self, "_vtext", None)
        if vt is None:
            try:
                import os as _os
                with open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "grindline_visits_lottery_text.json"),
                          encoding="utf-8") as fh:
                    vt = (json.load(fh) or {}).get("visits") or {}
            except Exception:
                vt = {}
            self._vtext = vt
        pool = ((vt.get("events") or {}).get(kind) or {}).get(key) or []
        if not pool:
            return None
        e = e or {}
        who = self.p._who(seat) if seat is not None else ""
        vals = {"visitor": who, "owner": self.p._who(owner) if owner is not None else who,
                "lot": self.p.lot_name(lot) if lot else "", "hours": h, "joy": e.get("joy", 0), "clout": e.get("clout", 0),
                "burnout": e.get("burnout_clear", 0), "draw": e.get("draw", 0), "price": money(e.get("pay_owner", 0))}
        line = str(self.p.rng.choice(pool))
        for k, v in vals.items():
            line = line.replace("{" + k + "}", str(v))
        line = line.replace("You's", "your").replace("{feature}", self.name(kind))
        import re as _re
        line = _re.sub(r"(?<=[a-z,] )You\b", "you", line)
        return line[len("Roz Tuttle: "):] if line.startswith("Roz Tuttle: ") else line

    def _shop_discount(self, seat, owner, e, own):
        """Corner Shop: the next Herald counter or Tier 1 shop item this seat buys this week is 20% off.
        Kept simple: the seat gets the discount as a cash refund note on the ledger when it buys (Property.discount)."""
        pct = float(e.get("buy_one_item_discount_pct", 0.2))
        self.p.shop_discount = getattr(self.p, "shop_discount", {})
        self.p.shop_discount[id(seat)] = (self.p.week, pct, owner if not own else None,
                                          float(e.get("owner_cut_pct", 0.25)))
        return f"{int(pct * 100)}% off one item this week"

    def take_shop_discount(self, seat, cost, tier=1):
        """0.7.11: spend a Corner Shop visit's discount on one Tier 1 shop item this week.
        Returns (price to pay, line to say). The Corner Shop's owner gets their cut from the bank."""
        d = (getattr(self.p, "shop_discount", {}) or {}).get(id(seat))
        if not d or d[0] != self.p.week or int(tier or 1) > 1:
            return cost, None
        wk, pct, owner, cut = d
        self.p.shop_discount.pop(id(seat), None)
        new = int(round(cost * (1 - pct)))
        line = f"Corner Shop coupon: {int(pct * 100)}% off ({money(cost)} -> {money(new)})."
        if owner is not None and owner is not seat:
            share = int(round(new * cut))
            if share > 0:
                owner.cash += share
                line += f" {self.p._who(owner)}'s shop gets a {money(share)} cut."
        return new, line

    def _clear_burnout(self, seat, n):
        removed = 0
        for pile in (seat.hand, seat.discard, seat.deck):
            i = 0
            while i < len(pile) and removed < n:
                if pile[i].get("id") == "burnout":
                    pile.pop(i)
                    removed += 1
                else:
                    i += 1
        return removed

    def after_land(self, seat, lot, players=None, ctx=None):
        """Landing on an improved lot counts as stopping in (rent already paid by Property)."""
        if lot is None or not self.improved(lot):
            return 0
        return self.stop_in(seat, lot, players, ctx, landed=True, hours_left=(ctx or {}).get("hours_left"))

    def after_walk(self, seat, players=None, ctx=None):
        """No landing stop this week: offer the best improved lot walked past (the last one) once."""
        if self.stopped.get(id(seat)) == self.p.week:
            return 0
        passed = [lid for lid in self.passed.get(id(seat), [])]
        if not passed:
            return 0
        lot = next((l for l in self.p.lots if l["id"] == passed[-1]), None)
        if lot is None:
            return 0
        return self.stop_in(seat, lot, players, ctx, landed=False, hours_left=(ctx or {}).get("hours_left"))

    # ------------------------------------------------------------------ Sunday
    def sunday(self, seat, mine):
        """Owner side effects on Sunday for one seat: Joy, Clout, B&B guests. Returns extra cash paid by the bank."""
        extra = 0
        mural_owned = False
        for l in mine:
            for a in self.addons.get(l["id"], []):
                eff = (self.add.get(a) or {}).get("effects") or {}
                if eff.get("owner_joy_sunday"):
                    self._joy(seat, int(eff["owner_joy_sunday"]) + (SE.on().garden_joy() if a == "community_garden" and SE.on() is not None else 0))
                if a == "security_gate" and CO.on() is not None and CO.on().gate_joy():
                    self._joy(seat, CO.on().gate_joy())            # 0.8.8: the Neighborhood Watch Charter
                if eff.get("owner_clout_every_n_sundays"):
                    mural_owned = True
            if self.built.get(l["id"]) == "bnb":
                sp = (self.sig.get("bnb") or {}).get("special") or {}
                gs = sp.get("guests") or {}
                n = int(gs.get("base", 1)) + int(self.guests.get(l["id"], 0))
                n += self._travellers_near(l, int(gs.get("traveller_radius", 2)))
                n = min(n, int(gs.get("cap", 6)))
                rate = float((sp.get("guest_rate") or {}).get(l.get("district"), 14))
                rate *= float(((self.ties.get(getattr(seat, "path_id", "")) or {}).get("bnb") or {}).get("guest_rate_mult", 1.0))
                rate *= CI.on().guest_mult() if CI.on() is not None else 1.0
                pay = int(round(n * rate * self.p.infl()))
                extra += pay
                self.p.log.append((self.p.week, f"{n} guests stayed at {self.p.lot_name(l)} (+{money(pay)} from the bank)."))
        if mural_owned:
            k = id(seat)
            self.sundays[k] = self.sundays.get(k, 0) + 1
            every = int(((self.add.get("mural") or {}).get("effects") or {}).get("owner_clout_every_n_sundays", 2))
            every = int(((self.ties.get(getattr(seat, "path_id", "")) or {}).get("mural") or {}).get("owner_clout_every_n_sundays", every))
            if self.sundays[k] % max(1, every) == 0:
                self._clout(seat, 1)
        if extra:
            seat.cash += extra
        return extra

    def _travellers_near(self, lot, radius):
        try:
            import grindline_play as gp
            tv = getattr(gp, "TRAVELLERS", None)
            b = self.p.board
            if tv is None or b is None:
                return 0
            sq = int(lot.get("square", -99))
            return sum(1 for pos in tv.pos.values() if b.dist(int(pos), sq) <= radius)
        except Exception:
            return 0

    def week_open(self, week):
        self.passed = {}
        self.footfall = {}
        self.guests = {}

    # ------------------------------------------------------------------ bots
    def bot_build(self, seat, ctx=None, reserve=0):
        mine = self.p.lots_of(seat)
        if not mine or self.addon_week.get(id(seat)) == self.p.week:
            return False
        bots = self.rules.get("bots") or {}
        prefer = list((bots.get("prefer") or {}).get(getattr(seat, "name", ""), []) or []) + list(self.add.keys())
        for l in sorted(mine, key=lambda x: -float(x.get("price", 0))):
            for aid in prefer:
                if self.addon_block(seat, l, aid):
                    continue
                if seat.cash - self.addon_cost(l, aid) < reserve:
                    continue
                return self.build_addon(seat, l, aid)
        return False

    # ------------------------------------------------------------------ save
    def to_state(self):
        return {"built": dict(self.built), "addons": {k: list(v) for k, v in self.addons.items()},
                "once": [list(x) for x in self.once]}

    def from_state(self, st):
        st = st or {}
        self.built = dict(st.get("built") or {})
        self.addons = {k: list(v) for k, v in (st.get("addons") or {}).items()}
        self.once = {tuple(x) for x in (st.get("once") or [])}

"""GRINDLINE shops (GRL-05, Gandor's design in GRL_shop_GAN_v0.1.json).

What you buy goes INTO your Life Deck as cards. One-shots play once and leave;
multi-use cards carry charges (pips); upgrades are permanent, like gear, and can
be raised to level 2 once. Bargain one-shots and multi-use cards fizzle on a d6
roll of 1 unless you bought the Extended Warranty at Auto & Tech.

The shop uses its own random stream, so the rivals' dice in the engine are not
consumed; a season with the shop off (--no-shop) plays exactly as before.
"""
import random
import re
import sys

import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules
import grindline_skills080 as SK


def _gp():
    return sys.modules.get("grindline_play")


def _set_menu(menu):
    gp = _gp()
    if gp and hasattr(gp, "set_menu"):
        gp.set_menu(menu)

ACT_OF = lambda w: 1 + (w - 1) // 6


def money(v):
    return f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"


class Shop:
    def __init__(self, sdata, seed, say=print, ask=input, auto=False, use_062=True):
        self.use_062 = bool(use_062)
        self.d = sdata
        self.items = {i["id"]: i for i in sdata["items"] if (self.use_062 or not i.get("exp_062"))}
        self.shops = sdata["shops"]
        self.by_space = {v["space"]: k for k, v in self.shops.items()}
        self.sets = sdata.get("sets", [])
        self.rng = random.Random(seed * 131 + 17)
        self.say, self.ask, self.auto = say, ask, auto
        _raw = self.ask

        def _safe(prompt=""):
            try:
                return _raw(prompt)
            except EOFError:                      # input closed: take the default; stop if it stays closed
                _safe.eof = getattr(_safe, "eof", 0) + 1
                if _safe.eof > 50:
                    raise SystemExit("Input closed. The season stops here.")
                return ""
        self.ask = _safe
        self.me = None
        self.week = 0
        self.specials = {}          # shop name -> list of item ids still on offer this week
        self.cat = {}               # shop name -> item id the Bodega cat sleeps on
        self.markdown = False
        self.upgrades = {}          # item id -> level (1 or 2)
        self.up_flags = {}          # item id -> (bargain, warranty)
        self.interview = 0          # one-shot interview bonus waiting for the next Interview Check
        self.study = 0              # study bonus waiting for the next study card
        self.skip = 0               # armed trap skips
        self.shield_week = 0        # rival_reset: rival events can't touch you this week
        self.first_card_done = False
        self.peek_pending = False
        self.main_char_weeks = []   # weeks each Main Character item was used
        self.main_char_paid = False
        self.ticker = []
        self.log = []

    # ---------- weekly rhythm ----------
    def week_open(self, week, me):
        self.week, self.me = week, me
        self.first_card_done = False
        self.markdown = self.rng.randint(1, 20) == 1 and week > 2
        self.specials, self.cat = {}, {}
        for name, s in self.shops.items():
            pool = [i for i in s["offers"] if i in self.items]
            n = 4 if self.markdown else 3
            self.specials[name] = self.rng.sample(pool, min(n, len(pool)))
            if name == "Corner Bodega" and self.specials[name]:
                self.cat[name] = self.specials[name][self.rng.randint(1, len(self.specials[name])) - 1]
        if self.markdown:
            self.ticker.append("Midnight Markdown Weekend: every shop shows four specials at 25% off.")
        cw = sum(self._up(i).get("cash_weekly", 0) for i in self.upgrades)
        if cw and me is not None:
            me.cash += cw
        if week % 4 == 0 and "commuter_bike" in self.upgrades and self._flawed("commuter_bike") and me is not None:
            me.cash -= 40                            # Gandor: a chain that slips, $40 a month
            self.ticker.append("Your bargain bike's chain slipped again. The repair shop knows your name. $40.")

    def _flawed(self, iid):
        b, w = self.up_flags.get(iid, (False, False))
        return b and not w

    def hand_cap_bonus(self):
        return sum(self._up(i).get("hand_cap_plus", 0) for i in self.upgrades)

    def hours_mod(self):
        h = sum(self._up(i).get("bonus_hours", 0) for i in self.upgrades)
        if "refurb_laptop" in self.upgrades and self._flawed("refurb_laptop"):
            h -= 1                                   # Gandor: the battery dies, -1 hour a week
        return h

    def extra_draw(self):
        return sum(self._up(i).get("draw", 0) for i in self.upgrades)

    def _up(self, iid):
        it = self.items[iid]
        if self.upgrades.get(iid) == 2 and it.get("level2"):
            eff = dict(it["effects"])
            eff.update(it["level2"]["effects"])
            return eff
        return it["effects"]

    # ---------- prices ----------
    def price(self, iid, bargain):
        it = self.items[iid]
        p = it["bargain"] if (bargain and it.get("bargain")) else it["retail"]
        if self.markdown:
            p = round(p * 0.75)
        if self._punch():
            p = round(p * 0.85)
        return p

    def _punch(self):
        """Barnaby's Preferred-Customer Card (a Herald counter) is live this week. Human seat only."""
        news = getattr(_gp(), "NEWS", None)
        return bool(self._shopper is not None and news is not None and news.punch_card_on(self._shopper))

    _shopper = None         # the human seat while its shop window is open: rivals pay the plain price

    # ---------- landing ----------
    def land(self, p, pos, players):
        name = self.by_space.get(pos)
        if not name:
            return
        if getattr(p, "human", False):
            if not self.auto:
                self._visit(p, name)
            else:
                self._auto_visit(p, name)
        else:
            self._rival_visit(p, name)

    def _rival_visit(self, p, name):
        offers = self.specials.get(name, [])
        afford = [i for i in offers if self.items[i]["kind"] != "upgrade" and p.cash > self.price(i, False) * 4 and i != self.cat.get(name)]
        if not afford or self.rng.random() > 0.5:
            return
        iid = self.rng.choice(afford)
        it = self.items[iid]
        price = self.price(iid, False)
        p.cash -= price
        eff = it["effects"]
        if eff.get("joy"):
            RL.over(p, joy=eff["joy"], bought=True)
            p.bonus_joy = min(25, p.bonus_joy + eff["joy"])
        if eff.get("clout"):
            RL.over(p, clout=eff["clout"], bought=True)
            p.standing = min(30, p.standing + eff["clout"])
        offers.remove(iid)
        self.ticker.append(f"{p.name.split()[0]} grabbed the {it['name']} at {name} before you could.")
        gp = _gp()
        if gp and hasattr(gp, "record_event"):
            who = gp._short_seat_name(p)
            gp.record_event(p, {
                "type": "buy", "category": "shop", "shop": name, "item_id": iid,
                "item": it["name"], "price": price, "bargain": False,
                "caption": f"{who} bought {it['name']} (-${price:,.0f}).",
            })

    def _auto_visit(self, p, name):
        """Autopilot buying for bots: one affordable special with a comfortable cushion."""
        offers = [i for i in self.specials.get(name, []) if i != self.cat.get(name) and p.tier >= self.items[i]["buy_tier"]]
        for iid in offers:
            it = self.items[iid]
            if it["kind"] == "upgrade" and iid in self.upgrades:
                continue
            bargain = bool(it.get("bargain")) and self.rng.random() < 0.5
            cost = self.price(iid, bargain)
            if p.cash >= cost + 900:
                self._buy(p, iid, bargain, cost, warranty=False, shop=name)
                return

    def _visit(self, p, name):
        s = self.shops[name]
        self._shopper = p
        import grindline_coop089 as CP
        import grindline_rail090 as RA
        cp = CP.on()                          # 0.8.9: partners at Harborline Fresh Market and Midtown Print & Press
        if cp is not None:
            cp.shop_joy(p)
        haggled = spun = petted = False
        rl = RL.on()                          # 0.7.17: one haggle and one spin a week for each shop, however often you walk in
        if rl is not None:
            haggled, spun = rl.shop_done("haggle", name), rl.shop_done("wheel", name)
        again = "this visit" if rl is None else "this week"
        disc = {}
        shown = list(self.specials.get(name, []))      # numbering stays fixed for the whole visit
        sold = set()
        self.say(f" SHOP  {name}" + ("  (Midnight Markdown: 25% off)" if self.markdown else "") + ". Buying here takes no more hours.")
        gp = _gp()
        try:
            while True:
                offers = self.specials.get(name, [])
                ups = [i for i in s["offers"] if self.upgrades.get(i) == 1 and self.items[i].get("level2")]
                self.say(f" Cash {money(p.cash)}.  Today's specials:")
                rows = []
                menu_opts = []
                for iid in shown:
                    it = self.items[iid]
                    if iid in sold:
                        rows.append(None)
                        self.say(f"   {len(rows)}. [sold: {it['name']}]")
                        menu_opts.append({
                            "key": str(len(rows)), "label": f"Buy {it['name']}", "cost": "", "effect": self.why(it),
                            "button_label": f"{it['name']} · Sold", "disabled": True, "disabled_reason": "Already sold",
                            "category": "buy", "item_id": iid,
                        })
                        continue
                    kind = {"one_shot": "one-shot", "multi_use": f"{it.get('charges', 1)} uses", "upgrade": "upgrade"}[it["kind"]]
                    r = self.price(iid, False) * (1 - disc.get(iid, 0))
                    b = self.price(iid, True) * (1 - disc.get(iid, 0)) if it.get("bargain") else None
                    cat = "   [the cat is asleep on it]" if self.cat.get(name) == iid and not petted else ""
                    tier = f"   [needs Tier {it['buy_tier']}]" if p.tier < it["buy_tier"] else ""
                    owned = "   [you own it]" if it["kind"] == "upgrade" and iid in self.upgrades else ""
                    rows.append(iid)
                    row_idx = len(rows)
                    price = f"${r:,.0f}" + (f" (bargain ${b:,.0f})" if b else "")
                    why_s = self.why(it)
                    self.say(f"   {row_idx}. {it['name']} ({kind}), {price}: {why_s}{cat}{tier}{owned}")
                    dis_reason = None
                    if self.cat.get(name) == iid and not petted:
                        dis_reason = "Pet the cat first"
                    elif p.tier < it["buy_tier"]:
                        dis_reason = f"Need Tier {it['buy_tier']}"
                    elif it["kind"] == "upgrade" and iid in self.upgrades:
                        dis_reason = "Already owned"
                    elif p.cash < round(r):
                        dis_reason = f"Need ${round(r):,}, you have ${int(p.cash):,}"
                    menu_opts.append({
                        "key": str(row_idx), "label": f"Buy {it['name']}", "cost": f"${round(r):,}", "effect": why_s,
                        "button_label": f"Buy {it['name']} · ${round(r):,} · {why_s}",
                        "disabled": bool(dis_reason), "disabled_reason": dis_reason,
                        "category": "buy", "item_id": iid,
                    })
                    if b is not None:
                        b_dis = dis_reason if (dis_reason and not dis_reason.startswith("Need $")) else (f"Need ${round(b) - p.cash:,.0f} more" if p.cash < round(b) else None)
                        menu_opts.append({
                            "key": f"b{row_idx}", "label": f"Bargain {it['name']}", "cost": f"${round(b):,}", "effect": "Half price. 1 in 6 chance of a flaw.",
                            "button_label": f"Bargain {it['name']} · ${round(b):,} · 1-in-6 flaw",
                            "disabled": bool(b_dis), "disabled_reason": b_dis,
                            "category": "bargain", "item_id": iid,
                        })
                for iid in ups:
                    it = self.items[iid]
                    rows.append(("L2", iid))
                    l2p = it["level2"]["price"]
                    self.say(f"   {len(rows)}. Raise your {it['name']} to level 2, ${l2p:,}")
                    l2_dis = f"Need ${l2p - p.cash:,.0f} more" if p.cash < l2p else None
                    menu_opts.append({
                        "key": str(len(rows)), "label": f"Upgrade {it['name']}", "cost": f"${l2p:,}", "effect": "Level 2",
                        "button_label": f"Upgrade {it['name']} · ${l2p:,} · Level 2",
                        "disabled": bool(l2_dis), "disabled_reason": l2_dis,
                        "category": "upgrade", "item_id": iid,
                    })
                extras = []
                r060 = (self.ctx or {}).get("data", {}).get("meta", {}).get("rules_060") if isinstance(getattr(self, "ctx", None), dict) else None
                if name == "Pawn & Refurb":
                    # 0.7.7 (Michael's bug): nothing left on the shelf means nothing to haggle on
                    left = self._haggle_rows(rows, p)
                    h_why = (f"Already haggled {again}" if haggled else
                             (None if left else ("Nothing here you can buy yet" if self._haggle_rows(rows)
                                                 else "Nothing left to haggle on")))
                    if not h_why:
                        extras.append("h haggle")
                    menu_opts.append({
                        "key": "h", "label": "Haggle", "cost": "Free", "effect": f"25% off on {self._haggle_dc()}+",
                        "button_label": f"Haggle · 25% off one item on {self._haggle_dc()}+",
                        "disabled": bool(h_why), "disabled_reason": h_why,
                        "category": "action",
                    })
                if name == "The Boardwalk":
                    if not spun:
                        extras.append("w spin the Prize Wheel ($10)")
                    w_dis = f"Already spun {again}" if spun else (f"Need $10" if p.cash < 10 else None)
                    menu_opts.append({
                        "key": "w", "label": "Spin Prize Wheel", "cost": "$10", "effect": "d12 prize",
                        "button_label": "Spin Prize Wheel · $10 · d12 prize",
                        "disabled": bool(w_dis), "disabled_reason": w_dis,
                        "category": "action",
                    })
                if name == "Corner Bodega" and self.cat.get(name):
                    rest = [c for c in p.hand if c.get("type") == "rest"]
                    cat_joy = r060.get("cat_joy") if r060 else 0
                    freecat = SK.of(p) is not None and SK.of(p).bodega_ready(p)      # 0.8.0: Bodega Regular
                    if not petted:
                        if freecat:
                            extras.append(f"p pet the cat (it knows you: no card, +{cat_joy or 2} Joy)")
                        elif rest:
                            rname = rest[0].get("name", "Rest card")
                            extras.append(f"p pet the cat (spends your {rname}, +{cat_joy} Joy)" if cat_joy else f"p pet the cat (spends your {rname})")
                        else:
                            self.say("   (The cat only moves for someone holding a Rest card. You aren't.)")
                    p_dis = "Already petted" if petted else ("Need a Rest card in hand" if not rest and not freecat else None)
                    eff_c = f"+{cat_joy} Joy" if cat_joy else "Moves cat"
                    menu_opts.append({
                        "key": "p", "label": "Pet the Cat", "cost": "free" if freecat else "1 Rest card", "effect": eff_c,
                        "button_label": f"Pet the Cat · {'It knows you, no card' if freecat else '1 Rest card'} · {eff_c}",
                        "disabled": bool(p_dis), "disabled_reason": p_dis,
                        "category": "action",
                    })
                menu_opts.append({
                    "key": "", "label": "Leave Shop", "cost": "", "effect": "",
                    "button_label": "Leave Shop", "disabled": False, "disabled_reason": None,
                    "category": "leave",
                })
                _set_menu({
                    "id": "shop_visit",
                    "title": name,
                    "subtitle": ("Midnight Markdown: 25% off · " if self.markdown else "") + f"Cash: {money(p.cash)}",
                    "input_mode": "buttons",
                    "shop": name,
                    "markdown": self.markdown,
                    "options": menu_opts,
                })
                self.say("   Buy: a number (retail) or b and a number (bargain, e.g. b2)" + ("; " + ", ".join(extras) if extras else "") + "; Enter to leave.")
                a = self.ask(" Shop? ").strip().lower()
                if a in ("", "e", "leave", "n"):
                    return
                if a == "h" and "h haggle" in extras:
                    haggled = True
                    if rl is not None:
                        rl.shop_mark("haggle", name)
                    m = p.meters(self.ctx["data"], self.ctx["prices"], self.ctx["deeds_by_id"])
                    sk = SK.of(p)                                          # 0.8.0: Haggling, and Smart Shopper
                    hk = 2 * sk.rank(p, "haggling") if sk else 0
                    safe = bool(sk and sk.has(p, "smart_shopper"))
                    cb = cp.haggle(p, spend=True) if cp is not None else 0
                    rb = RA.on().haggle(p) if RA.on() is not None else 0          # 0.9.0: price tags seen at Cedar Ridge
                    add = m['clout'] // 10 + hk + cb + rb
                    need = self._haggle_dc()
                    worse = "a bad roll changes nothing" if safe else "9 or less and every price goes up 10%"
                    roll = (gp.own_roll(p, self.rng, 20, "Haggle at Pawn & Refurb",
                                        f"Roll your d20. You add +{m['clout'] // 10} for Clout" + (f" and +{hk} for Haggling" if hk else "") + (f" and +{cb} for your flyers" if cb else "") + (f" and +{rb} from Cedar Ridge" if rb else "") + f": {need} or more wins 25% off, {worse}.",
                                        helps={"parts": ([(f"Clout {m['clout']}", m['clout'] // 10)] if m['clout'] >= 10 else []) + ([("Haggling", hk)] if hk else []) + ([("Midtown Print & Press", cb)] if cb else []) + ([("Cedar Ridge", rb)] if rb else []), "target": need, "die": 20,
                                                      "passes": max(0, min(20, 21 - need + add)),
                                                      "note": "25% off one item. " + ("Smart Shopper: a bad roll never raises a price." if safe else "A total of 9 or less, and every price goes up 10%.")})
                            if gp and hasattr(gp, "own_roll") else self.rng.randint(1, 20))
                    tot = roll + add
                    if tot >= need:
                        pick = self._choose_row(rows, " Haggle on which item? ", p)
                        if pick:
                            disc[pick] = 0.25
                            self.say(f"   Rolled {roll} +{add} = {tot}. The owner sighs. 25% off the {self.items[pick]['name']}.")
                    elif tot <= 9 and not safe:
                        for iid in offers:
                            disc[iid] = -0.10
                        self.say(f"   Rolled {roll} +{add} = {tot}. Prices just went up 10%. The owner is already on the phone to the Ticker.")
                        self.ticker.append("The Pawn & Refurb owner says somebody tried to haggle with him. Prices are up. You know who you are.")
                    else:
                        self.say(f"   Rolled {roll} +{add} = {tot}. The owner shrugs. The price is the price.")
                    continue
                if a == "h" and name == "Pawn & Refurb":
                    self.say(f"   {h_why or 'Not now'}.")     # 0.7.7: say why instead of 'type a number'
                    continue
                if a == "w" and "w spin the Prize Wheel ($10)" in extras:
                    spun = True
                    if rl is not None and p.cash >= 10:
                        rl.shop_mark("wheel", name)
                    if p.cash < 10:
                        self.say("   You need $10.")
                        continue
                    p.cash -= 10
                    r = (gp.own_roll(p, self.rng, 12, "Spin the Prize Wheel",
                                     "Roll your d12 for the wheel: 1-6 a sticker, 7-9 Joy, 10-11 a free Bodega card, 12 the E-Bike voucher.")
                         if gp and hasattr(gp, "own_roll") else self.rng.randint(1, 12))
                    if r <= 6:
                        self.say(f"   The wheel says {r}. You win a sticker. It says I SPUN THE WHEEL.")
                    elif r <= 9:
                        _w81 = RL.over(p, joy=2, bought=True)
                        p.bonus_joy = min(25, p.bonus_joy + 2)
                        self.say(f"   The wheel says {r}. Joy +2. The lights were very bright.{_w81}")
                    elif r <= 11:
                        pool = [i for i in self.shops["Corner Bodega"]["offers"] if self.items[i]["kind"] == "one_shot"]
                        iid = self.rng.choice(pool)
                        self._add_card(p, iid, bargain=False, warranty=False)
                        self.say(f"   The wheel says {r}. A free {self.items[iid]['name']} goes into your deck.")
                    else:
                        self.say(f"   The wheel says 12! A Commuter E-Bike voucher: half price today.")
                        disc["commuter_bike"] = 0.5
                        if "commuter_bike" not in offers:
                            offers.append("commuter_bike")
                        if "commuter_bike" not in shown:
                            shown.append("commuter_bike")
                    continue
                if a == "p" and any(x.startswith("p pet the cat") for x in extras):
                    rest = [c for c in p.hand if c.get("type") == "rest"]
                    if SK.of(p) is not None and SK.of(p).bodega_ready(p):
                        petted = True
                        SK.of(p).use(p, "bodega_regular")
                        SK.of(p).add(p, "bodega_regular", joy=int((r060 or {}).get("cat_joy") or 2))
                        continue
                    if not rest:
                        self.say("   The cat wants a Joy card first. You have no Rest card in hand. The cat does not care.")
                        continue
                    p.hand.remove(rest[0])
                    p.discard.append(rest[0])
                    petted = True
                    if r060 and r060.get("cat_joy"):
                        _w81 = RL.over(p, joy=r060["cat_joy"], bought=True)
                        p.bonus_joy = min(25, p.bonus_joy + r060["cat_joy"])          # GEM-20 (Clock): the cat is worth +2 Joy
                        self.say(f"   You spend your {rest[0].get('name', 'Rest card')} petting the cat (+{r060['cat_joy']} Joy). It moves, offended.{_w81}")
                    else:
                        self.say(f"   You spend your {rest[0].get('name', 'Rest card')} petting the cat. It moves, offended.")
                    continue
                bargain = a.startswith("b")
                key = a[1:] if bargain else a
                if not key.isdigit() or not (1 <= int(key) <= len(rows)):
                    self.say("   Type a number, b and a number, or Enter to leave.")
                    continue
                row = rows[int(key) - 1]
                if row is None:
                    self.say("   You already bought that one.")
                    continue
                if isinstance(row, tuple):
                    iid = row[1]
                    cost = self.items[iid]["level2"]["price"]
                    if p.cash < cost:
                        self.say(f"   That's ${cost:,}. You have {money(p.cash)}.")
                        continue
                    p.cash -= cost
                    self.upgrades[iid] = 2
                    self._apply_once(p, self.items[iid]["level2"]["effects"])
                    self.say(f"   Your {self.items[iid]['name']} is now level 2.{self.lost81}")
                    self.log.append((self.week, f"You raised your {self.items[iid]['name']} to level 2."))
                    if gp and hasattr(gp, "record_event"):
                        gp.record_event(p, {
                            "type": "buy", "category": "shop_upgrade", "shop": name, "item_id": iid,
                            "item": f"{self.items[iid]['name']} Lv2", "price": cost,
                            "caption": f"You upgraded {self.items[iid]['name']} (-${cost:,}).",
                        })
                    continue
                iid, it = row, self.items[row]
                if self.cat.get(name) == iid and not petted:
                    self.say("   The cat is asleep on it. You'd have to pet the cat first.")
                    continue
                if p.tier < it["buy_tier"]:
                    self.say(f"   The clerk looks at your badge. Tier {it['buy_tier']} and up.")
                    continue
                if it["kind"] == "upgrade" and iid in self.upgrades:
                    self.say("   You already own one.")
                    continue
                if bargain and not it.get("bargain"):
                    self.say("   There's no bargain version of that one.")
                    bargain = False
                cost = round(self.price(iid, bargain) * (1 - disc.get(iid, 0)))
                _pr = getattr(gp, "PROPERTY", None) if gp else None          # 0.7.11: Corner Shop coupon
                if _pr is not None and getattr(_pr, "ext", None) is not None and p.cash >= cost * 0.8:
                    cost, _line = _pr.ext.take_shop_discount(p, cost, it.get("buy_tier", 1))
                    if _line:
                        self.say("   " + _line)
                warranty = False
                if name == "Auto & Tech":
                    w_extra = round(cost * 0.2)
                    w_total = round(cost * 1.2)
                    _set_menu({
                        "id": "shop_warranty",
                        "title": f"Extended Warranty · {it['name']}",
                        "subtitle": f"Add +${w_extra:,} so it never fizzles? (Total ${w_total:,})",
                        "input_mode": "buttons",
                        "options": [
                            {"key": "y", "label": "Add Warranty", "cost": f"+${w_extra:,}", "effect": "Never fizzles",
                             "button_label": f"Add Warranty · +${w_extra:,} · Never fizzles",
                             "disabled": p.cash < w_total, "disabled_reason": (f"Need ${w_total - p.cash:,.0f} more" if p.cash < w_total else None)},
                            {"key": "n", "label": "Skip Warranty", "cost": "$0", "effect": "Keep base price",
                             "button_label": "Skip Warranty · $0", "disabled": False, "disabled_reason": None},
                        ],
                    })
                    w = self.ask(f"   Extended Warranty for ${w_extra:,} more? It means it never fizzles. (y/n) ").strip().lower()
                    if w.startswith("y"):
                        cost = w_total
                        warranty = True
                    else:
                        self.say("   The clerk sighs, audibly.")
                if p.cash < cost:
                    self.say(f"   That's ${cost:,}. You have {money(p.cash)}.")
                    continue
                self._buy(p, iid, bargain, cost, warranty or self._punch(), name)
                sold.add(iid)
                if iid in offers:
                    offers.remove(iid)
        finally:
            self._shopper = None
            _set_menu(None)

    @staticmethod
    def why(it):
        """Gandor's 'why' line for the player, without the designer notes in brackets."""
        w = re.sub(r"\s*\([^)]*(NEW|flaw_|cash_d6|level2|one-shot:|multi-use:|extra for)[^)]*\)", "", it.get("why", ""))
        w = w.replace(" The life-sim's quiet second path.", "")
        return w.strip()

    def _haggle_rows(self, rows, p=None):
        """Rows a haggle can still go on: unsold items, not an upgrade you already own, and (0.7.8) nothing
        above your tier, since a discount you can't use wastes the visit's one haggle."""
        tier = int(getattr(p, "tier", 99) or 99) if p is not None else 99
        return [r for r in rows if isinstance(r, str) and r in self.items
                and not (self.items[r].get("kind") == "upgrade" and r in self.upgrades)
                and int(self.items[r].get("buy_tier", 1) or 1) <= tier]

    @staticmethod
    def _haggle_dc():
        """14, or 13 while Small Business Saturday is the city's law (0.8.8)."""
        import grindline_council088 as CO
        return 14 + (CO.on().haggle() if CO.on() is not None else 0)

    def _choose_row(self, rows, prompt, p=None):
        opts = []
        ok = set(self._haggle_rows(rows, p))
        if not ok:
            return None                 # 0.7.7: never open a pick window with nothing in it
        for i, r in enumerate(rows, 1):
            if r in ok:
                it = self.items[r]
                opts.append({
                    "key": str(i), "label": it["name"], "cost": "", "effect": "25% off",
                    "button_label": f"{it['name']} · 25% off", "disabled": False, "disabled_reason": None,
                })
        _set_menu({
            "id": "shop_haggle_pick",
            "title": "Haggle Success",
            "subtitle": "Pick which item gets 25% off.",
            "input_mode": "buttons",
            "options": opts + [{"key": "", "label": "Never mind", "button_label": "Never mind", "cost": "",
                                "effect": "", "disabled": False, "disabled_reason": None, "category": "leave"}],
        })
        try:
            a = self.ask(prompt).strip()
        finally:
            _set_menu(None)
        if a.isdigit() and 1 <= int(a) <= len(rows) and rows[int(a) - 1] in ok:
            return rows[int(a) - 1]
        return None

    def _buy(self, p, iid, bargain, cost, warranty, shop):
        it = self.items[iid]
        p.cash -= cost
        lost81 = ""
        if SK.of(p) is not None:
            SK.of(p).bought(p)               # 0.8.0: Regular Customer
        if it["kind"] == "upgrade":
            self.upgrades[iid] = 1
            self.up_flags[iid] = (bargain, warranty)
            self._apply_once(p, it["effects"])
            lost81 = self.lost81
            what = f"{it['name']} (upgrade, yours to keep)"
        else:
            self._add_card(p, iid, bargain, warranty)
            what = f"{it['name']} ({'bargain' if bargain else 'retail'}{', warranty' if warranty else ''}), into your deck"
        if not self.auto:
            self.say(f"   Bought: {what}.{lost81}")
        self.log.append((self.week, f"You bought {it['name']} at {shop}."))
        gp = _gp()
        if gp and hasattr(gp, "record_event"):
            who = gp._short_seat_name(p)
            gp.record_event(p, {
                "type": "buy", "category": "shop", "shop": shop, "item_id": iid,
                "item": it["name"], "price": cost, "bargain": bargain,
                "caption": f"{who} bought {it['name']} (-${cost:,.0f}).",
            })

    def _add_card(self, p, iid, bargain, warranty):
        it = self.items[iid]
        card = {"id": iid, "type": "item", "name": it["name"], "kind": it["kind"],
                "charges": it.get("charges", 1), "bargain": bargain, "warranty": warranty,
                "hours": it["effects"].get("hours", 0)}
        p.discard.append(card)

    def _apply_once(self, p, eff):
        """One-time effects when an upgrade is bought or raised (joy, passive income)."""
        self.lost81 = ""
        if eff.get("joy"):
            self.lost81 = RL.over(p, joy=eff["joy"], bought=True)
            p.bonus_joy = min(25, p.bonus_joy + eff["joy"])
        if eff.get("passive_weekly"):
            p.passive_weekly += eff["passive_weekly"]

    # ---------- engine seams ----------
    def owned_ids(self, p):
        return {c["id"] for c in p.deck + p.discard + p.hand if c.get("type") == "item"} | set(self.upgrades)

    def interview_bonus(self, p):
        b = self.interview
        self.interview = 0
        if any(s["id"] == "set_business_casual" and set(s["items"]) <= self.owned_ids(p) for s in self.sets):
            b += 2
        return b

    def study_extra(self):
        b = self.study + sum(self._up(i).get("study_bonus", 0) for i in self.upgrades)
        self.study = 0
        return b

    def use_skip(self):
        perm = sum(self._up(i).get("skip_trap", 0) for i in self.upgrades)
        if self.skip > 0:
            self.skip -= 1
            return True
        if perm and self.week - getattr(self, "_perm_skip_week", -9) >= 4:     # level-2 bike: one trap a month
            self._perm_skip_week = self.week
            return True
        return False

    def shielded(self, p):
        return getattr(p, "human", False) and self.shield_week == self.week

    def extend(self, p, candidates, rem, used=()):
        for idx, card in enumerate(p.hand):
            if card.get("type") != "item" or id(card) in used:
                continue
            ch = card.get("hours", 0)
            if rem >= ch:
                candidates.append((5.0, idx, "item", card, ch, 0))

    def label(self, card):
        it = self.items[card["id"]]
        eff = it["effects"]
        bits = []
        if eff.get("hours"):
            bits.append(f"{eff['hours']}h")
        for k, t in (("bonus_hours", "+{}h this week"), ("joy", "Joy +{}"), ("clout", "Clout +{}"), ("cash", "+${}"),
                     ("interview_bonus", "+{} next interview"), ("study_bonus", "+{} Credentials on your next study"),
                     ("draw", "draw {}"), ("skip_trap", "skip the next trap")):
            if eff.get(k):
                bits.append(t.format(eff[k]))
        if eff.get("shred", 0) > 0:
            bits.append("clear a clutter card")
        if eff.get("shred", 0) < 0:
            bits.append("adds a Burnout")
        if eff.get("cash_d6"):
            bits.append("a gamble")
        if eff.get("no_ot_burnout"):
            bits.append("no overtime Burnout this week")
        if eff.get("peek_market"):
            bits.append("Roz's tip on the market")
        if eff.get("rival_reset"):
            bits.append("rivals leave you alone this week")
        if card["kind"] == "multi_use":
            bits.append(f"{card['charges']} use{'s' if card['charges'] > 1 else ''} left")
        if card.get("bargain") and not card.get("warranty"):
            bits.append("bargain: may fizzle")
        return f"{card['name']} (item): " + ", ".join(bits)

    def _tell_r2(self, p, title, lines):
        """hand play, week 17: a $200 storage unit paid $60 and nothing on the screen said so."""
        g = sys.modules.get("grindline_play")
        if g is not None and hasattr(g, "tell"):
            g.tell(p, title, lines, menu_id="notice_r2")

    def play(self, p, card, ctx):
        """Play an item card. Returns (bonus_hours, no_ot_burnout)."""
        it = self.items[card["id"]]
        eff = it["effects"]
        gone = card["kind"] == "one_shot"
        if card["kind"] == "multi_use":
            card["charges"] -= 1
            gone = card["charges"] <= 0
        if gone and card in p.hand:
            p.hand.remove(card)                    # leaves the deck for good
        if card.get("bargain") and not card.get("warranty") and RL.roll(
                p, self.rng, 6, f"Bargain check: {card['name']}", "It was half price. Roll your d6: on a 1 it does nothing.") == 1 \
                and not (SK.of(p) is not None and SK.of(p).flaw_stopped(p, card["name"])):
            if not self.auto:
                self.say(f"   FIZZLE  The {card['name']} lets you down. That's bargains for you.")
                self._tell_r2(p, f"{card['name']}: it fizzled", ["You bought it at half price, and this was the 1 in 6. It does nothing."])
            return 0, False
        bh = eff.get("bonus_hours", 0)
        if RL.on() is not None and RL.on().pays_when_full():
            RL.on().spill(p, {k: eff.get(k, 0) for k in ("joy", "clout")})
        if eff.get("joy"):
            p.bonus_joy = min(25, p.bonus_joy + eff["joy"])
        if eff.get("clout"):
            p.standing = min(30, p.standing + eff["clout"])
        if eff.get("cash"):
            p.cash += eff["cash"]
        if eff.get("cash_d6"):
            win = eff["cash_d6"][RL.roll(p, self.rng, 6, card["name"], "Roll your d6: "
                                         + ", ".join(f"{i} = ${v:,}" for i, v in enumerate(eff["cash_d6"], 1)) + ".") - 1]
            p.cash += win
            if not self.auto:
                self.say(f"   {'Nothing this time.' if not win else f'You win ${win:,}!'}")
                self._tell_r2(p, card["name"], [f"You win ${win:,}." if win else "Nothing in it this time."]
                              + ([f"It was fun to open: +{eff['joy']} Joy."] if eff.get("joy") else []))
            if win >= 400:
                self.ticker.append(f"Somebody in Crosstown just won ${win:,} on a {card['name']}. Roz is not jealous. Roz is a little jealous.")
        sh = eff.get("shred", 0)
        if sh > 0:
            p.shred_clutter(sh)
        elif sh < 0:
            for _ in range(-sh):
                p.add_clutter("burnout")
        if eff.get("interview_bonus"):
            self.interview += eff["interview_bonus"]
        if eff.get("study_bonus"):
            self.study += eff["study_bonus"]
        if eff.get("skip_trap"):
            self.skip += eff["skip_trap"]
        if eff.get("rival_reset"):
            self.shield_week = self.week
        if eff.get("draw"):
            for _ in range(eff["draw"]):
                if not p.deck and p.discard:
                    p.deck, p.discard = p.discard, []
                    self.rng.shuffle(p.deck)
                if p.deck:
                    p.hand.append(p.deck.pop())
        if eff.get("peek_market"):
            self.peek_pending = True
            if not self.auto:
                self.say("   Roz says she'll call you Sunday night, off the record, about next week's market.")
        # sets
        for s in self.sets:
            if s["id"] == "set_main_character" and card["id"] in s["items"] and not self.main_char_paid:
                self.main_char_weeks.append((self.week, card["id"]))
                recent = {i for w, i in self.main_char_weeks if self.week - w < 4} | ({"commuter_bike"} if "commuter_bike" in self.upgrades else set())
                if set(s["items"]) <= recent:
                    self.main_char_paid = True
                    RL.over(p, clout=s["bonus"]["clout"])
                    p.standing = min(30, p.standing + s["bonus"]["clout"])
                    self.ticker.append("Bike, gala, spa, all in one month. Crosstown has noticed you. Crosstown is taking notes.")
        return bh, bool(eff.get("no_ot_burnout"))

    def do_peek(self, rng, data, prices, week, roll_market):
        """The Hot Tip: see next week's market roll. Works on a copy of the engine's dice, so nothing is consumed."""
        self.peek_pending = False
        if week >= data["meta"]["max_weeks"]:
            return
        r2 = random.Random()
        r2.setstate(rng.getstate())
        pc = dict(prices)
        swing = roll_market(r2, data, pc, is_boom_week=(week + 1 == 22))
        word = {1: "a crash", 2: "a dip", 3: "a dip", 10: "a rally", 11: "a rally", 12: "a boom"}.get(swing, "a quiet week")
        moves = ", ".join(f"{t} ${prices[t]:,.0f} to ${pc[t]:,.0f}" for t in pc if t in prices)
        self.ticker.append(f"Roz, off the record: next week is {word}. {moves}. You didn't hear it from me.")

    def after_any(self, p):
        """Morning Person: hold all three items and the first card you play each week gives Joy +4 and clears a clutter card."""
        if self.first_card_done:
            return
        self.first_card_done = True
        for s in self.sets:
            if s["id"] == "set_morning_person" and set(s["items"]) <= self.owned_ids(p):
                RL.over(p, joy=s["bonus"]["joy"])
                p.bonus_joy = min(25, p.bonus_joy + s["bonus"]["joy"])
                p.shred_clutter(s["bonus"]["shred"])
                if not self.auto:
                    self.say("   Morning Person: Joy +4, one clutter card gone.")


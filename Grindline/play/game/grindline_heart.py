"""GRINDLINE: the Heart (GRL-06). NetRunner, 2026-12-16, from Gandor's GRL_heart_GAN_v0.1.json.

Every hour you sell is an hour you did not spend on someone. This layer gives the human seat:
  - an Ambition (two dealt at the Intake, keep one) with three milestones you work on with hours and cash;
  - five people with Closeness (-2..+5) whose asks arrive as Promise cards with a due week;
  - dilemmas (choices between two goods) that set flags the people and the ending remember;
  - an ending that reads a life: the dream's line, one line per person, money, the shape of your life, memories.

Rules kept from Gandor's design: a kept promise pays Joy and Closeness, never cash; a broken one costs Closeness,
never cash; Closeness never locks or unlocks a win. Rivals' rules and Coro's balance are untouched: this layer only
touches the human seat, and it uses its own random stream, so the rivals' dice are not consumed by it.

Build choices (for Gandor to rule on):
  - Promise cards sit beside your hand (always visible until kept or broken) instead of being shuffled into the deck,
    so a due-in-1 ask can't be lost to a bad draw. They still compete with your shifts for the week's hours.
  - Asks are scheduled at a random week inside their act; the Sunday Call repeats every third week.
  - "spread over N weeks" milestones are N parts, one part a week, hours and cash split evenly.
"""
import json
import os
import random
import sys

import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules
import grindline_skills080 as SK


def _winter83(h):
    """0.8.3: a promise takes an hour less in winter, with Seasons & Festivals ticked."""
    import grindline_seasons083 as SE
    return SE.on().promise_hours(h) if SE.on() is not None else h


def _gp():
    return sys.modules.get("grindline_play")


def _set_menu(menu):
    gp = _gp()
    if gp and hasattr(gp, "set_menu"):
        gp.set_menu(menu)

HERE = os.path.dirname(os.path.abspath(__file__))
ROLE = {"partner": "partner", "kid": "kid", "friend": "best friend", "parent": "mom", "mentor": "mentor"}


def load(path=None):
    with open(path or os.path.join(HERE, "grindline_heart.json"), encoding="utf-8") as f:
        return json.load(f)


ACT_WEEKS = {1: (1, 6), 2: (7, 12), 3: (13, 18), 4: (19, 24)}      # grindline_modes.apply_mode swaps in the season's acts


def act_of(week):
    return max(a for a in (1, 2, 3, 4) if a == 1 or week >= ACT_WEEKS[a][0])


class Heart:
    tune076 = None      # 0.7.6 (Clock GEM-185, GRL-10 levers 3-4): set by grindline076.install; None = 0.7.5 rules

    def __init__(self, hdata, seed, difficulty="thick", say=print, ask=input, auto=False, temper="balanced"):
        self.d = hdata
        self.rng = random.Random((seed or 0) * 7919 + 17)
        self.diff = difficulty
        self.say, self.ask, self.auto = say, ask, auto
        self.V = {}                                # Shakespeare's spoken layer (grindline_voice_hd.json), set by the play layer
        self.vrng = random.Random(seed * 53 + 11)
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
        self.cast = {c["id"]: c for c in hdata["cast"]}
        self.names = {c["id"]: c["default_name"] for c in hdata["cast"]}
        self.close = {c["id"]: int(c["start"]) for c in hdata["cast"]}
        self.flags = []
        self.amb = None
        self.milestone = 0
        self.parts = 0
        self.lock = False
        self.live = []          # promise cards in play: dict(card fields + who, due)
        self.kept, self.broken = [], []
        self.schedule = {}      # week -> [(who, ask)]
        self.dilemmas = {}      # week -> [dilemma]
        self.hours_fx = []      # (until_week or None, hours)
        self.interview = 0
        self.visited = set()
        self.week_acts = set()
        self.ticker = []        # lines for this Sunday
        self.life = []          # (week, line) for the ending
        self.coach_left = 0
        self.coach_broken = False
        self.done_dl = set()
        self.cosign_roll = None
        self.me = None
        self.ctx = {}
        self.week = 1
        self.temper = temper    # autopilot only: "grinder", "balanced" or "heart" (how much a bot values people)

    # ------------------------------------------------------------------ intake
    def intake(self, me):
        self.me = me
        offers = self.rng.sample(self.d["ambitions"], 2)
        g80 = _gp()
        chosen = ((g80.PLAY.get("person") or {}).get("dream") or "") if g80 is not None else ""       # 0.8.0: picked on the welcome's eighth page
        if self.auto:
            self.amb = offers[0]
        else:
            c = str([a["id"] for a in offers].index(chosen) + 1) if chosen in [a["id"] for a in offers] else self._ask_dream(offers)
            self.amb = offers[1] if c == "2" else offers[0]
            self.say(f" You keep {self.amb['name']}. Three steps: " + ", then ".join(m["name"] for m in self.amb["milestones"]) + ".")
            self.say("")
            self.say(" And five people who are part of your life whether you have time or not:")
            for cid, c in self.cast.items():
                self.say(f"   {self.names[cid]}, your {ROLE[cid]}. {c['wants']}")
            _set_menu({
                "id": "heart_rename_confirm",
                "title": "Your People",
                "subtitle": "Five people who are part of your life whether you have time or not. Keep their names or rename them.",
                "body_lines": [f"{self.names[cid]}, your {ROLE[cid]}. {c['wants']}" for cid, c in self.cast.items()],
                "input_mode": "buttons",
                "options": [
                    {"key": "", "label": "Keep Names", "cost": "", "effect": "Use default names", "button_label": "Keep These Names", "disabled": False, "disabled_reason": None},
                    {"key": "y", "label": "Rename Cast", "cost": "", "effect": "Enter custom names", "button_label": "Rename", "disabled": False, "disabled_reason": None},
                ],
            })
            try:
                c = self.ask(" Rename anyone? (y, or Enter to keep them) ").strip().lower()
            finally:
                _set_menu(None)
            if c.startswith("y"):
                for cid in self.cast:
                    _set_menu({
                        "id": "heart_rename_input",
                        "title": f"Name Your {ROLE[cid].title()}",
                        "subtitle": f"Leave blank to keep {self.names[cid]}.",
                        "input_mode": "text",
                        "options": [
                            {"key": "", "label": f"Keep {self.names[cid]}", "cost": "", "effect": "", "button_label": f"Keep {self.names[cid]}", "disabled": False, "disabled_reason": None},
                        ],
                    })
                    try:
                        n = self.ask(f"   Name for your {ROLE[cid]} (Enter keeps {self.names[cid]}): ").strip()
                    finally:
                        _set_menu(None)
                    if n and n.lower() != "save":
                        self.names[cid] = n[:24]
        self._plan()

    def _ask_dream(self, offers):
        self.say("")
        self.say(" Before the first shift: two dreams are dealt to you. Keep one. Nobody else will know.")
        for i, a in enumerate(offers, 1):
            self.say(f"   {i}. {a['name']}: {a['pitch']}")
        _set_menu({
            "id": "heart_intake_dream",
            "title": "Choose Your Ambition",
            "subtitle": "Two dreams are on the table. Keep one.",
            "input_mode": "buttons",
            "options": [
                {
                    "key": str(i),
                    "label": a["name"],
                    "cost": "",
                    "effect": a["pitch"],
                    "button_label": f"{a['name']} · {a['pitch']}",
                    "disabled": False,
                    "disabled_reason": None,
                    "ambition_id": a["id"],
                } for i, a in enumerate(offers, 1)
            ],
        })
        try:
            c = self.ask(" Keep which dream (1 or 2)? ").strip()
        finally:
            _set_menu(None)
        return c

    def _plan(self):
        due_shift = 1 if self.diff == "story" else 0
        for cid, c in self.cast.items():
            asks = list(c["asks"])
            if self.diff == "master":
                first = dict(asks[0])
                for act in (2, 3, 4):
                    extra = dict(first, id=f"{first['id']}_m{act}", act=act)
                    extra.pop("repeats", None)
                    asks.append(extra)
            for a in asks:
                if a.get("repeats"):
                    for w in range(3, ACT_WEEKS[4][1] + 1, 3):
                        self.schedule.setdefault(w, []).append((cid, dict(a, id=f"{a['id']}_{w}", _base=a["id"])))
                    continue
                act = a.get("act") or 1
                lo, hi = ACT_WEEKS[act]
                hi = max(lo, hi - max(0, a["due_in"] - 1 - due_shift))
                if act == 1 and a["id"] == "pr_kid_recital":
                    lo = 2
                w = self.rng.randint(lo, hi)
                self.schedule.setdefault(w, []).append((cid, dict(a, _base=a["id"])))
        by_act = {}
        for dl in self.d["dilemmas"]:
            by_act.setdefault(dl["act"], []).append(dl)
        for act, dls in by_act.items():
            lo, hi = ACT_WEEKS[act]
            weeks = list(range(lo + 1, hi + 1))
            self.rng.shuffle(weeks)
            for dl in dls:
                if dl["id"] in ("dl_overtime_recital", "dl_last_shift"):
                    continue          # fired by their own conditions
                w = weeks.pop() if weeks else hi
                self.dilemmas.setdefault(w, []).append(dl)

    # ------------------------------------------------------------------ helpers
    def nm(self, cid):
        return self.names.get(cid, cid)

    def clamp(self, cid):
        self.close[cid] = max(-2, min(5, self.close[cid]))
        t = self.tune076
        if t and t["act_fn"](max(1, int(getattr(self, "week", 1) or 1))) <= 2:
            self.close[cid] = min(t["act_cap"], self.close[cid])      # GRL-10 lever 3: +5 waits for Act 3

    def flag(self, f):
        if f and f not in self.flags:
            self.flags.append(f)

    def meters(self):
        c = self.ctx
        return self.me.meters(c["data"], c["prices"], c["deeds_by_id"])

    def apply(self, eff, why="", who=None, story_choice=False, title=""):
        """Apply an effects dict to the human seat (Gandor's keys + the engine's own fields)."""
        if story_choice:
            self._last_ks = None
        me = self.me
        if not eff:
            return
        if isinstance(eff.get("closeness"), int):              # a promise's closeness is the asker's
            eff = dict(eff, closeness={who: eff["closeness"]} if who else {})
        half = (self.diff == "story")
        rl = RL.on()
        _r17 = getattr(_gp(), "R17", None) if _gp() is not None else None
        _ks = _r17.get("keepsakes") if _r17 is not None else None
        _ks_hit = bool(story_choice and _ks is not None and _ks.has_overflow(me, eff, rl))
        if rl is not None and rl.pays_when_full():  # points that do not fit on a full meter are paid out
            if _ks_hit:
                if eff.get("cred"):
                    rl.spill(me, {"cred": eff.get("cred", 0)})
            else:
                rl.spill(me, {k: eff.get(k, 0) for k in ("joy", "clout", "cred")})
        if _ks_hit:
            _over_ks = {}
            for _mk, _cap, _cur in (("joy", 25, int(getattr(me, "bonus_joy", 0) or 0)), ("clout", 30, int(getattr(me, "standing", 0) or 0))):
                _mv = int(eff.get(_mk, 0) or 0)
                if _mv > 0:
                    _rm = max(0, int(rl.room(me, _mk))) if (rl is not None and hasattr(rl, "room")) else max(0, _cap - _cur)
                    if _mv > _rm:
                        _over_ks[_mk] = (_mv, _rm, _mv - _rm)
            _cat = "promise" if str(why).startswith("pr_") or who else (
                "heart_dilemma" if str(why).startswith("dl_") else (
                    "six_oclock" if str(why).startswith("ms_") else (
                        "dawnwick" if str(why).startswith("ss_") else "evening_scene"
                    )
                )
            )
            _sid_ks = str(why or who or _cat)
            _ks_added = _ks.grant_story_overflow(me, _sid_ks, category=_cat, week=self.week, title=title)
            _ks_info = _ks_added or _ks.resolve_keepsake(_sid_ks, category=_cat, title=title)
            self._last_ks = {"over": _over_ks, "added": _ks_added, "name": str((_ks_info or {}).get("name") or "")}
        if eff.get("joy"):
            me.bonus_joy = max(-10, min(25, me.bonus_joy + eff["joy"]))
        if eff.get("cash"):
            me.cash += eff["cash"]
        if eff.get("clout"):
            me.standing = max(0, min(30, me.standing + eff["clout"]))
        if eff.get("cred"):
            me.credentials = max(0, min(100, me.credentials + eff["cred"]))
        if eff.get("shred"):
            if eff["shred"] > 0:
                me.shred_clutter(eff["shred"])
            else:
                for _ in range(-eff["shred"]):
                    me.add_clutter("burnout")
        if eff.get("burnout"):
            for _ in range(eff["burnout"]):
                me.add_clutter("burnout")
        if eff.get("legacy"):
            for _ in range(eff["legacy"]):
                me.legacy_tiles.append(("joy", 5))
        if eff.get("debt"):
            me.debt += eff["debt"]
        if eff.get("passive_weekly"):
            me.passive_weekly += eff["passive_weekly"]
        if eff.get("interview_bonus"):
            self.interview += eff["interview_bonus"]
        for cid, v in (eff.get("closeness") or {}).items():
            if cid == "chosen":
                cid = getattr(self, "chosen", None) or max(self.close, key=lambda k: self.close[k])
            if v < 0 and half:
                v = -((-v + 1) // 2)
            self.close[cid] += v
            self.clamp(cid)
        if eff.get("flag"):
            self.flag(eff["flag"])
        if eff.get("hours_weekly"):
            until = self.week + eff.get("weeks", 99) - 1 if eff.get("weeks") else None
            self.hours_fx.append((until, eff["hours_weekly"]))
        if eff.get("commute_hours"):
            self.hours_fx.append((None, -eff["commute_hours"]))
        if eff.get("housing_down") and me.housing_idx > 0 and not me.loft_owned:
            me.housing_idx -= 1
        r060 = (self.ctx or {}).get("data", {}).get("meta", {}).get("rules_060") if isinstance(self.ctx, dict) else None
        if eff.get("tier_up") and me.tier < 6:
            open_wk = r060["tier_open_week"].get(str(me.tier + 1), 0) if r060 else 0
            if r060 and self.week < open_wk:
                if not self.auto:
                    self.say(f"   Tier {me.tier + 1} doesn't open until week {open_wk}.")
            else:
                old_tier = me.tier
                me.tier += 1
                sig = me.path["signature_cards"].get(str(me.tier))
                if sig:
                    me.add_card_to_deck(sig)
                if not self.auto:
                    self.say(f"   You're {me.path['titles'][me.tier - 1]} now.")
                gp = _gp()
                if gp and hasattr(gp, "record_event"):
                    gp.record_event(me, {
                        "type": "promo", "from_tier": old_tier, "tier": me.tier, "job": me.role_title,
                        "caption": f"You promoted to Tier {me.tier}: {me.role_title}.",
                    })
        if eff.get("job_lost"):
            me.tier = max(1, me.tier - 1)
            if SK.of(me) is None or not SK.of(me).clout_safe(me, 6):
                me.standing = max(0, me.standing - 6)
            if not self.auto:
                self.say(f"   You're out of that job. Back to {me.path['titles'][me.tier - 1]}, and a little less standing at work.")
            self.life.append((self.week, f"You lost the job and started again as {me.path['titles'][me.tier - 1]}."))
        if eff.get("milestone_progress"):
            for _ in range(eff["milestone_progress"]):
                self._advance(free=True)
        if eff.get("milestone_lock"):
            self.lock = True
        if eff.get("deed_half_price"):
            self._buy_rival_deed()
        if eff.get("break_promise"):
            for pc in [x for x in self.live if x["_base"] == eff["break_promise"]]:
                self._break(pc)
        if eff.get("keep_promise"):
            for pc in [x for x in self.live if x["_base"] == eff["keep_promise"]]:
                self.hours_fx.append((self.week, -_winter83(pc["hours"])))     # going costs the promise's hours this week
                self._keep(pc, played=False)

    def _cheap_rival_deed(self):
        """The cheapest lot of a rival that you can pay for at half price: (id, owner, price), or None."""
        c = self.ctx
        for did, owner in sorted(c.get("deed_owners", {}).items(), key=lambda kv: c["deeds_by_id"][kv[0]]["cost"]):
            cost = c["deeds_by_id"][did]["cost"] / 2.0
            if owner is not self.me and self.me.cash >= cost:
                return did, owner, cost
        return None

    def _buy_rival_deed(self):
        c = self.ctx
        owners = c.get("deed_owners", {})
        got = self._cheap_rival_deed()
        if got:
            did, owner, cost = got
            owner.deeds.pop(did, None)
            owner.cash += cost
            self.me.cash -= cost
            self.me.deeds[did] = {"mortgaged": False}
            owners[did] = self.me
            line = f"You buy {owner.name.split()[0]}'s {c['deeds_by_id'][did].get('name', 'deed')} for ${cost:,.0f}."
            self.say(" " + line)
            if RL.on() is not None and RL.on().is_on("deed_named"):       # 0.8.0 step 3, hand play: nothing said what was bought
                self._tell_r2("The deed is yours", [line + " Its rent comes to you from now on."])
            return
        self.say(" There's nothing of theirs you can afford this week. The moment passes.")

    # ------------------------------------------------------------------ the week
    def week_open(self, week, me, ctx):
        self.week, self.me, self.ctx = week, me, ctx
        self.week_acts = set()
        self.ticker = []
        act = act_of(week)
        if week == ACT_WEEKS[act][0] and act > 1:
            self._act_laters(act)
            self._word_kept(act - 1)
        self._life_beats(week)
        story_shift = 1 if self.diff == "story" else 0
        for cid, a in self.schedule.get(week, []):
            pc = dict(a, who=cid, due=week + a["due_in"] - 1 + story_shift)
            self.live.append(pc)
            if not self.auto:
                self.say(f" ASK  {self.nm(cid)}: \"{a['name']}\"  ({a['hours']}h, by week {pc['due']}).")
                line = self.vl("promise_ask", pc["_base"])
                if line:
                    self.say(f"      {line}")
        if self.amb and self.amb["id"] == "amb_coach" and self.coach_left > 0:
            self.live.append({"id": f"coach_{week}", "_base": "coach", "name": "Practice With the Team", "who": "kid",
                              "hours": 2, "due": week, "keep": {"joy": 1}, "break": {"closeness": {"kid": -1}}, "coach": True})
        due_now = [x for x in self.live if x["due"] == week and not x.get("coach")]
        if due_now and not self.auto:
            line = self.vl("promise_due", due_now[0]["who"], name=self.nm(due_now[0]["who"]), promise=due_now[0]["name"]) \
                or self.vl("promise_due", "generic", name=self.nm(due_now[0]["who"]), promise=due_now[0]["name"])
            if line:
                self.say(f" DUE  {line}")
        recital = [x for x in self.live if x["_base"] == "pr_kid_recital"]
        if recital and "dl_overtime_recital" not in self.done_dl:
            self._dilemma(next(d for d in self.d["dilemmas"] if d["id"] == "dl_overtime_recital"))
        r060 = (ctx or {}).get("data", {}).get("meta", {}).get("rules_060") if isinstance(ctx, dict) else None
        max_weeks = (ctx or {}).get("data", {}).get("meta", {}).get("max_weeks", 24) if isinstance(ctx, dict) else 24
        for dl in list(self.dilemmas.get(week, [])):
            if dl["id"] == "dl_dream_or_rent":
                if self.milestone >= 3 or self.lock:
                    continue                 # GEM-09 (Tally, seed 7319): the dream is done or locked; nothing left to fund
                _rl94 = RL.on()
                if _rl94 is not None and hasattr(_rl94, "mends_094") and _rl94.mends_094() and me is not None:
                    _m94 = float((_rl94.gm094 or {}).get("dream_or_rent_under_months_rent", dl.get("only_under_months_rent", 2)))
                    _d94 = (ctx or {}).get("data") if isinstance(ctx, dict) else None
                    _sold94 = sum(1 for q in ((ctx or {}).get("players") or []) if getattr(q, "loft_owned", False)) if isinstance(ctx, dict) else 0
                    _rent94 = float(me.monthly_rent(_d94, _sold94)) if (_d94 and hasattr(me, "monthly_rent")) else 600.0
                    if float(me.cash) >= _m94 * _rent94:
                        if week < max_weeks and dl["id"] not in self.done_dl and all(x.get("id") != dl["id"] for x in self.dilemmas.get(week + 1, [])):
                            self.dilemmas.setdefault(week + 1, []).append(dl)
                        continue
            if dl["id"] == "dl_promotion_move":
                if me.tier >= 6:
                    continue
                if r060:
                    open_wk = r060["tier_open_week"].get(str(me.tier + 1), 0)
                    if week < open_wk:
                        if open_wk <= max_weeks and dl["id"] not in self.done_dl:
                            self.dilemmas.setdefault(open_wk, []).append(dl)
                        continue         # GEM-42 (Tally): don't charge Harborline commute/closeness while tier is GEM-20 locked
            self._dilemma(dl)
        if week >= 20 and "dl_last_shift" not in self.done_dl and self.milestone == 2:
            tgt = ctx["data"]["win_conditions"]["standard_target"]
            if self.meters()["bankroll"] >= tgt:
                self._dilemma(next(d for d in self.d["dilemmas"] if d["id"] == "dl_last_shift"))

    def _life_beats(self, week):
        c = self.close
        lines = []
        L = lambda key, default, cid: self.vl("life_without_you", key, name=self.nm(cid).split(" (")[0]) or default
        if week == 9:
            lines.append(L("partner_pottery", f"{self.nm('partner')} has started a pottery class on Thursdays. The bowls are getting rounder.", "partner"))
            if c["partner"] <= -1:
                lines.append(L("partner_dinner_out", f"{self.nm('partner')} has been eating dinner at a friend's most nights.", "partner"))
        if week == 12 and c["kid"] <= 0:
            lines.append(L("kid_grows", f"{self.nm('kid')} grew an inch this act.", "kid"))
        if week == ACT_WEEKS[3][0] + 1 and "took_credit" in self.flags and RL.on() is not None:
            self._reply_all()
        if week == ACT_WEEKS[3][0] + 1:         # the week after a co-signed loan comes due (14 in the 24-week season)
            r = self.cosign_roll if self.cosign_roll is not None else RL.roll(
                self.me, self.rng, 6, f"{self.nm('friend')}'s startup", "Roll your d6 for luck. 4 or more and the startup gets its first client.")
            up = (r >= 3) if self.cosign_roll is not None else (r >= 4)   # Gandor 12-20 1c: a loan that didn't default means the startup made it
            if up:
                lines.append(L("friend_startup_up", f"{self.nm('friend')}'s startup landed its first real client.", "friend")
                             + (" He called you first." if c["friend"] >= 1 else ""))
                self.flag("startup_took_off")
            else:
                lines.append(L("friend_startup_down", f"{self.nm('friend')}'s startup folded this week.", "friend")
                             + (" He came round with beer." if c["friend"] >= 1 else ""))
                self.flag("startup_folded")
        if week == 18:
            lines.append(L("mentor_retires_there" if c["mentor"] >= 2 else "mentor_retires_absent", f"{self.nm('mentor')} cleared her desk today.", "mentor"))
        if week == 19:
            lines.append(L("kid_ten", f"{self.nm('kid')} turned ten.", "kid"))
            if c["kid"] < 0:
                lines.append(L("kid_stops_asking", f"{self.nm('kid')} doesn't ask about your day anymore.", "kid"))
        # the rivals have lives too (Gandor's rivals notes, Shakespeare's lines)
        for wk, key, sec in ((5, "Tanner Vance", "rival_ambition_hint"), (6, "Sloane Mercer", "rival_ambition_hint"), (7, "Devon Cho", "rival_ambition_hint"),
                             (10, "tanner_softball", "rival_heart")):
            if week == wk and self.vl(sec, key):
                self.ticker.append(self.vl(sec, key))
        if week == 15 and self.ctx.get("players"):
            rv = [q for q in self.ctx["players"] if not (getattr(q, "human", False) or getattr(q, "person", False))]
            if rv and max(rv, key=lambda q: q.count_burnout_hangry()).name == "Sloane Mercer" and self.vl("rival_heart", "sloane_burnout"):
                self.ticker.append(self.vl("rival_heart", "sloane_burnout"))
        if week == 20 and self.ctx.get("players"):
            dv = [q for q in self.ctx["players"] if q.name == "Devon Cho"]
            if dv and dv[0].cash < 600 and self.vl("rival_heart", "devon_sells_boat"):
                self.ticker.append(self.vl("rival_heart", "devon_sells_boat"))
        for l in lines:
            self.ticker.append(l)
            self.life.append((week, l))

    def _tell_r2(self, title, lines):
        """0.7.16 r2 follow-up: money that moves at an act's start got only a ticker line, so -$1,500 was easy to miss."""
        try:
            g = _gp()
            if g is not None:
                g.tell(self.me, title, lines, menu_id="notice_r2")
        except Exception:
            pass

    def _reply_all(self):
        """0.7.17, Gandor 12-22: "Take the credit" is remembered. Second week of Act 3: a d20 plus a tenth of your Clout, 14 to get
        away with it. Words: Shakespeare, grindline_rulings-0142_words_SHK_v1.json."""
        w = RL.on().doc.get("reply_all")
        gp = _gp()
        if not w or gp is None:
            return
        ck = int(self.meters()["clout"]) // 10
        pr = SK.of(self.me).dispute(self.me) if SK.of(self.me) is not None else 0             # People Reading
        add, need = ck + pr, int(w["need"])
        gp.tell(self.me, "Reply All", [w["line"], w["ask"].format(add=add, need=need) + (f" {pr} of that is People Reading." if pr else "")], menu_id="notice_r2", button="Read the Replies")
        roll = gp.own_roll(self.me, self.rng, 20, "Reply All", w["ask"].format(add=add, need=need),
                           helps={"parts": ([(f"Clout {int(self.meters()['clout'])}", ck)] if ck else []) + ([("People Reading", pr)] if pr else []), "target": need, "die": 20,
                                  "passes": max(0, min(20, 21 + add - need)), "note": w["note"]})
        r = w["blows_over"] if roll + add >= need else w["sticks"]
        self.apply(r["effects"], r["title"])
        self.ticker.append(r["ticker"])
        self._tell_r2(r["title"], [r["line"].format(roll=roll, add=add), r["amounts"]])

    def _act_laters(self, act):
        if act == 2 and "returned_wallet" in self.flags:
            self.interview += 3
            self.ticker.append("The wallet's owner runs the Trades Hall. He remembers you. (+3 on your next interview.)")
        if act == 3 and "cosigned" in self.flags:
            self.flag("cosign_settled")  # GEM-09: the loan has come due; only now does it become a memory
            r = RL.roll(self.me, self.rng, 6, f"{self.nm('friend')}'s loan is due",
                        "You signed for it. Roll your d6: 1 or 2 and you pay $1,500, 3 and it is even, 4 or more and you get $800.")
            self.cosign_roll = r         # GEM-19: link Week 13 co-sign outcome with Week 14 startup fate
            if r <= 2:
                self.me.cash -= 1500
                self.ticker.append(f"{self.nm('friend')}'s loan came due and the startup couldn't pay. Your name was on it: -$1,500.")
                self._tell_r2(f"{self.nm('friend')}'s loan came due", ["The startup could not pay it back, and you signed for it. You pay $1,500."])
            elif r >= 4:
                self.me.cash += 800
                self.ticker.append(f"{self.nm('friend')} paid you $800. \"Interest, you idiot.\"")
                self._tell_r2(f"{self.nm('friend')} paid you $800", ["The loan you signed for is paid back. \"Interest, you idiot.\""])
            else:
                self._tell_r2(f"{self.nm('friend')}'s loan is paid", ["The startup paid the bank back on time. You owe nothing."])
        if act == 4 and "helped_rival" in self.flags:
            self.me.cash += 1000
            self.ticker.append("The rival you lent money to paid you back $1,000, with a note.")
            self._tell_r2("Paid back", ["The rival you helped pays you back $1,000, with a note."])

    def _dilemma(self, dl):
        if dl["id"] in self.done_dl:
            return
        opts = list(dl["options"])
        if dl["id"] == "dl_rival_drowning" and not any(o is not self.me for o in self.ctx.get("deed_owners", {}).values()):
            opts = [o for o in opts if not o["effects"].get("deed_half_price")]
        _deed = None
        if dl["id"] == "dl_rival_drowning" and not self.auto and RL.on() is not None and RL.on().is_on("deed_named"):
            _deed = self._cheap_rival_deed()                 # hand play: "Buy the deed, half price" named no deed and no price
            if _deed is None:
                opts = [o for o in opts if not o["effects"].get("deed_half_price")]
        self.done_dl.add(dl["id"])
        if self.auto:
            def score(o):
                e = o["effects"]
                money = e.get("cash", 0) / 300.0 + e.get("clout", 0) / 3.0 + 3 * e.get("tier_up", 0) - 4 * e.get("job_lost", 0) - 2 * e.get("hours_weekly", 0) * -1 / 2
                heart = sum(v for v in (e.get("closeness") or {}).values()) + e.get("joy", 0) / 4.0 + (2 if e.get("keep_promise") else 0) - (2 if e.get("break_promise") else 0)
                w = {"grinder": (1.0, 0.2), "balanced": (0.6, 0.6), "heart": (0.2, 1.0)}.get(self.temper, (0.5, 0.5))
                return w[0] * money + w[1] * heart + self.rng.random()
            pick = opts[self.rng.randrange(len(opts))] if self.temper == "balanced" else max(opts, key=score)
        else:
            self.say("")
            self.say(f" CHOICE  {dl['name']}")
            self.say(f"   {self._names_in(dl['text'])}")
            for i, o in enumerate(opts, 1):
                self.say(f"   {i}. {self._names_in(o['label'])}")
            gp = _gp()
            wt = (gp.window_text_061() if gp and hasattr(gp, "window_text_061") else {}).get("dilemmas", {})
            wt_dl = wt.get(dl["id"], {})
            wt_opts = {wo.get("label"): wo.get("button_label", "") for wo in wt_dl.get("options", [])}
            _r17_dl = getattr(gp, "R17", None) if gp is not None else None
            _ks_dl = _r17_dl.get("keepsakes") if _r17_dl is not None else None
            menu_opts = []
            for i, o in enumerate(opts, 1):
                lbl = self._names_in(o["label"])
                eff_s = gp._dilemma_effect_summary(o.get("effects")) if gp and hasattr(gp, "_dilemma_effect_summary") else ""
                for _cid in (o.get("effects") or {}).get("closeness") or {}:      # hand play: "Kid -1, Partner -1" for Robin and Sam
                    eff_s = eff_s.replace(f"{_cid.title()} ", f"{self.nm(_cid)} ")
                eff_s = eff_s.replace("h/wk", " hours a week")
                _ks_dl_over = bool(_ks_dl is not None and self.me is not None and _ks_dl.has_overflow(self.me, o.get("effects") or {}, RL.on()))
                if _ks_dl_over:
                    eff_s = _ks_dl.rewrite_effect_text(eff_s)
                _lt80 = SK.of(self.me).later(self.me, o, dl["id"]) if SK.of(self.me) is not None else ""      # People Reading
                if _lt80:
                    eff_s = f"{eff_s}. {_lt80}" if eff_s else _lt80
                blbl = self._names_in(wt_opts.get(o["label"]) or "") or (f"{lbl} · {eff_s}" if eff_s else lbl)
                if _ks_dl_over and ("(full: $" in blbl or "fit, and $" in blbl):
                    blbl = _ks_dl.rewrite_effect_text(blbl)
                if _deed and (o.get("effects") or {}).get("deed_half_price"):
                    _dd = self.ctx["deeds_by_id"][_deed[0]].get("name", "lot")
                    eff_s = f"${_deed[2]:,.0f}, half price, {int(o['effects'].get('joy', 0)):+d} Joy"
                    lbl = f"Buy {_deed[1].name.split()[0]}'s {_dd}"
                    blbl = f"{lbl} · {eff_s}"
                menu_opts.append({
                    "key": str(i),
                    "label": lbl,
                    "cost": "",
                    "effect": eff_s,
                    "button_label": blbl,
                    "disabled": False,
                    "disabled_reason": None,
                })
            _set_menu({
                "id": "heart_dilemma",
                "dilemma_id": dl["id"],
                "title": wt_dl.get("title") or dl["name"],
                "subtitle": self._names_in(dl["text"]),
                "input_mode": "buttons",
                "options": menu_opts,
            })
            try:
                while True:
                    a = self.ask(" Which? ").strip()
                    if a.isdigit() and 1 <= int(a) <= len(opts):
                        pick = opts[int(a) - 1]
                        break
                    self.say(" Type the number of a choice.")
            finally:
                _set_menu(None)
        eff = dict(pick["effects"])
        if dl["id"] == "dl_found_wallet" and pick["label"] == "Return it":
            self.flag("returned_wallet")
        _tier16 = int(getattr(self.me, "tier", 0) or 0)
        self.apply(eff, why=dl["id"], story_choice=True, title=self._names_in(dl["name"]))
        if not self.auto and int(getattr(self.me, "tier", 0) or 0) > _tier16:
            if _gp() is not None and hasattr(_gp(), "tell_promotion"):
                _gp().tell_promotion(self.me, _tier16)
        gp = _gp()
        if gp and hasattr(gp, "record_event") and self.me is not None:
            gp.record_event(self.me, {
                "type": "event",
                "kind": "dilemma",
                "dilemma_id": dl["id"],
                "name": dl["name"],
                "choice": self._names_in(pick["label"]),
                "caption": f"{dl['name']}: {self._names_in(pick['label'])}.",
            })
        after = self.vl("dilemma_after", dl["id"], pick["label"])
        if after and not self.auto:
            self.say(f"   {after}")
        self.life.append((self.week, f"{dl['name']}: {pick['label'][:1].lower() + pick['label'][1:]}."))

    def vl(self, *keys, **kw):
        """A line from the spoken layer by key path; lists pick one; names follow the player's renames."""
        node = self.V
        for k in keys:
            if not isinstance(node, dict) or k not in node:
                return ""
            node = node[k]
        if isinstance(node, list):
            used = self.__dict__.setdefault("_vused", set())
            fresh = [x for x in node if x not in used]
            if not fresh:
                used.difference_update(node)
                fresh = list(node)
            node = self.vrng.choice(fresh) if fresh else ""
            if node:
                used.add(node)
        if not isinstance(node, str):
            return ""
        try:
            node = node.format(you="you", **kw)
        except (KeyError, IndexError):
            return ""
        return self._names_in(node)

    def _names_in(self, t):
        for cid, default in ((c["id"], c["default_name"]) for c in self.d["cast"]):
            t = t.replace(default.split(" (")[0], self.names[cid].split(" (")[0])
        return t

    def hours_mod(self, me, week):
        self.hours_fx = [(u, h) for (u, h) in self.hours_fx if u is None or u >= week]
        return sum(h for _, h in self.hours_fx)

    # ------------------------------------------------------------------ cards
    def _ms(self):
        if not self.amb or self.milestone >= 3:
            return None
        return self.amb["milestones"][self.milestone]

    def _parts(self, ms):
        n = ms.get("needs", "")
        if "spread over" in n:
            return int(n.split("spread over")[1].split()[0])
        return 1

    def _needs_ok(self, ms):
        me, c, n = self.me, self.close, ms.get("needs", "")
        m = self.meters()
        aid, k = self.amb["id"], ms["n"]
        if self.lock:
            return False, "you stayed one more year"
        t = self.tune076
        if t and k in (2, 3):                                   # GRL-10 lever 4: steps 2 and 3 wait for their act
            need = t["ms2_act"] if k == 2 else t["ms3_act"]
            if t["act_fn"](max(1, int(getattr(self, "week", 1) or 1))) < need:
                return False, f"Act {need} or later"
        tests = {
            ("amb_truck", 1): (10 in self.visited, "visit the DMV / Permit Office first"),
            ("amb_truck", 2): (len(me.deeds) > 0 or me.cash >= 3000, "own a deed or have $3,000"),
            ("amb_truck", 3): (sum(1 for v in c.values() if v >= 2) >= 2, "two people at Closeness +2"),
            ("amb_house", 1): (c["parent"] >= 1, f"{self.nm('parent')} at Closeness +1"),
            ("amb_band", 1): (m["clout"] >= 20, "Clout 20"),
            ("amb_band", 3): (c["friend"] >= 2, f"{self.nm('friend')} at Closeness +2"),
            ("amb_degree", 1): (me.credentials > 0, "earn any credential first"),
            ("amb_degree", 3): (c["parent"] >= 1 or c["kid"] >= 1, "someone in the seats (Closeness +1)"),
            ("amb_marathon", 1): (me.count_burnout_hangry() <= 3, "Burnout 3 or less"),
            ("amb_marathon", 2): (me.count_burnout_hangry() <= 3, "Burnout 3 or less"),
            ("amb_marathon", 3): (me.count_burnout_hangry() <= 2, "Burnout 2 or less"),
            ("amb_cabin", 1): (act_of(self.week) >= 2, "Act 2 or later"),
            ("amb_cabin", 2): (me.tier >= 4, "Tier 4"),
            ("amb_cabin", 3): ("shift" not in self.week_acts, "a week with no shifts"),
            ("amb_novel", 1): ("rest" in self.week_acts, "play a Rest card this week first"),
            ("amb_novel", 3): (c["friend"] >= 2, f"{self.nm('friend')} at Closeness +2 (a first reader)"),
            ("amb_coach", 1): (c["kid"] >= 1, f"{self.nm('kid')} at Closeness +1"),
            ("amb_coach", 2): (self.coach_left == 0, "the season is under way"),
            ("amb_coach", 3): (not self.coach_broken and self.parts >= 0, "no season practice missed"),
            ("amb_garden", 1): (m["clout"] >= 25, "Clout 25"),
            ("amb_garden", 2): (20 in self.visited, "visit City Hall / Courts first"),
            ("amb_garden", 3): (sum(1 for v in c.values() if v >= 1) >= 3, "three people at Closeness +1"),
            ("amb_lights", 1): (10 in self.visited, "visit the DMV / Permit Office first"),
            ("amb_lights", 3): ("shift" not in self.week_acts and max(c.values()) >= 3, "a week with no shifts, and someone at Closeness +3"),
        }
        ok, why = tests.get((aid, k), (True, ""))
        return ok, why

    def extend(self, me, candidates, rem, week):
        """Add the human's Promise and Ambition cards to the week's choices, and enforce no-shift weeks."""
        self.me = me
        if "no_shift" in self.week_acts:
            candidates[:] = [c for c in candidates if c[2] != "shift"]
        for pc in self.live:
            if pc.get("_played_week") == week:
                continue
            if self.auto and self.temper == "grinder" and (pc["due"] > week or pc.setdefault("_coin", self.rng.random()) < 0.5):
                continue                       # a grinder bot only keeps half its last-minute promises
            _h83 = _winter83(pc["hours"])
            if rem >= _h83:
                urgency = 3.0 if pc["due"] <= week else 1.2
                urgency *= {"grinder": 0.15, "balanced": 0.6, "heart": 1.0}.get(self.temper, 1.0)
                candidates.append((urgency + 0.15 * max(0, 3 - self.close[pc["who"]]), -1, "promise", pc, _h83, 0))
        ms = self._ms()
        if ms and self.parts_week != week:
            n = self._parts(ms)
            h = -(-ms["hours"] // n)
            cash = -int(ms.get("cash", 0)) // n if ms.get("cash", 0) < 0 else 0
            ok, _ = self._needs_ok(ms)
            if self.amb["id"] in ("amb_truck", "amb_hospitality") and ms["n"] == 3 and me.path_id in ("hospitality", "entrepreneur"):
                h = h // 2
            if ok and rem >= h and me.cash >= cash:
                candidates.append((1.6, -1, "milestone", {"ms": ms, "hours": h, "cash": cash, "part": self.parts + 1, "of": n}, h, cash))

    parts_week = None

    def play(self, me, act, payload, week):
        if act == "promise":
            payload["_played_week"] = week
            self._keep(payload, played=True)
        elif act == "milestone":
            self.parts_week = week
            self.parts += 1
            if self.parts >= payload["of"]:
                self._advance()
            elif not self.auto:
                self.say(f" You put in the hours: {payload['ms']['name']}, part {self.parts} of {payload['of']}.")
                self._show16(f"Your dream: {self.amb['name']}",
                             [f"You put in the hours for {payload['ms']['name']}. That is part {self.parts} of {payload['of']}."])

    def after_play(self, me, act, payload, week):
        self.week_acts.add(act)
        if act == "milestone" and payload["ms"].get("needs", "").startswith(("take a whole week off", "a week with no shifts")):
            self.week_acts.add("no_shift")

    def _advance(self, free=False):
        ms = self._ms()
        if not ms:
            return
        self.milestone += 1
        self.parts = 0
        line = f"{self.amb['name']}: {ms['name']}" + (" (done)" if self.milestone < 3 else ". DONE.")
        self.life.append((getattr(self, "week", 0), line))
        if not self.auto:
            self.say(f" DREAM  {line}")
            ml = (self.V.get("ambition_milestone") or {}).get(self.amb["id"]) or []
            _ln16 = ""
            if len(ml) >= self.milestone and self.milestone < 3:
                _ln16 = self._names_in(ml[self.milestone - 1])
                self.say(f"   {_ln16}")
            if self.milestone < 3:
                self._show16(f"Your dream: {self.amb['name']}", [f"{ms['name']} is done. Step {self.milestone} of 3.", _ln16])
        if ms.get("cash", 0) > 0:
            self.me.cash += ms["cash"]
        if self.amb["id"] == "amb_coach" and self.milestone == 2 and not free:
            pass
        if self.amb["id"] == "amb_coach" and self.milestone == 1:
            self.coach_left = 6
        if self.milestone == 3 and "bring one" in ms.get("needs", ""):
            ok = [c for c in self.close if self.close[c] >= 3] or list(self.close)
            pick = max(ok, key=lambda k: self.close[k])
            if not self.auto and len(ok) > 1:
                self.say(" Who comes with you?")
                for i, c in enumerate(ok, 1):
                    self.say(f"   {i}. {self.nm(c)}")
                _set_menu({
                    "id": "heart_bring_one",
                    "title": "Who Comes With You?",
                    "subtitle": f"Closeness decides who stands beside you for {self.amb['name']}.",
                    "input_mode": "buttons",
                    "options": [{
                        "key": str(i),
                        "label": self.nm(c),
                        "cost": "",
                        "effect": f"Closeness {self.close[c]:+d}",
                        "button_label": f"{self.nm(c)} · Closeness {self.close[c]:+d}",
                        "disabled": False,
                        "disabled_reason": None,
                    } for i, c in enumerate(ok, 1)],
                })
                try:
                    a = self.ask(" Which? ").strip()
                finally:
                    _set_menu(None)
                if a.isdigit() and 1 <= int(a) <= len(ok):
                    pick = ok[int(a) - 1]
            self.chosen = pick
            self.life.append((getattr(self, "week", 0), f"{self.nm(pick).split(' (')[0]} came with you."))
        if self.milestone == 3:
            if not self.auto:
                ml = (self.V.get("ambition_milestone") or {}).get(self.amb["id"]) or []
                done = (self._names_in(ml[2]) if len(ml) >= 3 else None) or (self.amb.get("ending_line") or {}).get("3")
                if done:
                    self.say(f"   {done}")
                self._show16(f"Your dream came true: {self.amb['name']}", [f"{ms['name']} is done. Step 3 of 3.", done or ""])
            rw = dict(self.amb["milestones"][2].get("reward") or {})
            if rw.get("cash_d6"):
                rw["cash"] = rw["cash_d6"][RL.roll(self.me, self.rng, 6, "A publisher reads your novel",
                                                   "Roll your d6. The higher, the bigger the check: "
                                                   + ", ".join(f"{i} = ${v:,}" for i, v in enumerate(rw["cash_d6"], 1)) + ".") - 1]
                if rw["cash"]:
                    self.ticker.append(f"A publisher wrote back about the novel: ${rw['cash']:,}.")
            self.apply(rw)
            self.flag("dream_done")

    def _keep(self, pc, played):
        if pc in self.live:
            self.live.remove(pc)
        self.kept.append(pc)
        pc["_week80"] = self.week
        t = self.tune076
        if t and pc.get("_base") == "pr_parent_call" and self.close.get("parent", 0) >= t["parent_cap"]:
            pc["keep"] = dict(pc.get("keep") or {}, closeness=0, joy=t["parent_joy"])   # GRL-10 lever 3
        if pc.get("coach"):
            self.coach_left = max(0, self.coach_left - 1)
            if self.coach_left == 0 and self.milestone == 1:
                self._advance()
        rl = RL.on()
        if rl is not None:
            rl.take_over()                       # this window speaks of this promise only
        self._last_ks = None
        self.apply(pc.get("keep"), why=pc.get("_base") or pc.get("id", ""), who=pc["who"], story_choice=True, title=self._names_in(pc.get("name") or ""))
        _ks_kept = getattr(self, "_last_ks", None)
        _sk80, _help80, _more80 = SK.of(self.me), [], {}
        if _sk80 is not None:
            _n80 = len(_sk80.of(self.me)["helped"])
            _sk80.nothing, _sk80.partly = [], []
            _j80, _c80 = _sk80.promise_kept(self.me)          # Neighborly, Promise Keeper
            _help80, _more80 = _sk80.of(self.me)["helped"][_n80:], {"joy": _j80, "clout": _c80}
        if not self.auto and played:
            self.say(f" KEPT  {pc['name']} with {self.nm(pc['who'])}.")
            line = self._kept_line(pc, self.vl("promise_kept", pc["who"], name=self.nm(pc["who"])))
            if line:
                self.say(f"      {line}")
            self._show16(f"Promise kept: {pc['name']}", [line or f"{self.nm(pc['who'])} will remember it."] + self._gain80(pc.get("keep"), _more80, _help80, _sk80, ks_kept=_ks_kept))

    def _kept_line(self, pc, line):
        """0.8.0 (Shakespeare: "Robin waved 'mid-song' at a volcano"): the line that belongs to this promise, or the plain one."""
        r17 = getattr(sys.modules.get("grindline_play"), "R17", None)
        paper = r17.get("paper") if r17 is not None else None
        if paper is None or pc.get("coach"):
            return line
        w, who = paper.w["a_kept_promise"], pc["who"]
        pool = (self.V.get("promise_kept") or {}).get(who) or []
        mine = [pool[i] for i in w["own"].get(pc.get("_base"), []) if i < len(pool)]
        if not mine:
            return self._names_in(w["plain"].get(who) or line)
        k = self.__dict__.setdefault("_kept_n", {})
        k[pc["_base"]] = k.get(pc["_base"], -1) + 1            # the same promise twice: the next line
        return self._names_in(mine[k[pc["_base"]] % len(mine)])

    def _ks_keep_words(self, ks_kept, rl):
        ks_over = (ks_kept or {}).get("over") or {}
        if not ks_over:
            return ""
        mnames = {"joy": "Joy", "clout": "Clout"}
        parts = []
        for k in ("joy", "clout"):
            if k not in ks_over:
                continue
            offered, fitted, _unfit = ks_over[k]
            prefix = RL.full_words(self.me, k) if (rl is not None and self.me is not None) else f"Your {mnames[k]} is full"
            if fitted <= 0:
                parts.append(f"{prefix}, so no more {mnames[k]} fit.")
            else:
                parts.append(f"{prefix}, so {fitted} of {offered} {mnames[k]} fit.")
        ks_name = str((ks_kept or {}).get("name") or "").strip()
        if ks_name:
            if (ks_kept or {}).get("added") is not None:
                parts.append(f"On your shelf: {ks_name}.")
            else:
                parts.append(f"{ks_name} is already on your shelf.")
        return " ".join(parts)

    def _gain80(self, keep, more, helped, sk=None, ks_kept=None):
        """0.8.0 (Oracle): everything you really got, who helped, and what did not fit. It said +2 Clout when it was +6."""
        rl, eff = RL.on(), dict(keep or {})
        each, words = rl.take_over() if rl is not None else ({}, "")
        ks_over = (ks_kept or {}).get("over") or {}
        ks_words = self._ks_keep_words(ks_kept, rl) if ks_over else ""
        if ks_words:
            words = f"{ks_words} {words}".strip() if words else ks_words
        if rl is None or not rl.new080:
            if ks_over:
                for k, (_off, _fit, unfit_n) in ks_over.items():
                    eff[k] = max(0, (eff.get(k) or 0) - unfit_n)
                return [self._gain16(eff), words]
            return [self._gain16(keep)]
        names, own = (("joy", "Joy"), ("clout", "Clout"), ("cred", "Credentials")), dict(eff)
        for k, (_off, _fit, unfit_n) in ks_over.items():
            own[k] = max(0, (own.get(k) or 0) - unfit_n)
            eff[k] = max(0, (eff.get(k) or 0) - unfit_n)
        for k, n in (more or {}).items():
            eff[k] = (eff.get(k) or 0) + n
        for k, n in each.items():
            eff[k] = max(0, (eff.get(k) or 0) - n)
        idle = sk.nothing_line(bool(words)) if sk is not None else ""
        if not helped:
            return [self._gain16(eff), words, idle]
        say = lambda e: " and ".join(f"+{int(e[k])} {w}" for k, w in names if (e.get(k) or 0) > 0)
        return [self._gain16(own), f"{' and '.join(n for n, _ in helped)} added {say(more)}.", f"In all: {say(eff)}." if say(eff) else "", words, idle]     # Shakespeare's lines

    def _gain16(self, eff):
        out = [f"{int(v):+d} {w}" for k, w in (("joy", "Joy"), ("clout", "Clout"), ("cred", "Credentials"), ("legacy", "Legacy"))
               for v in [(eff or {}).get(k, 0) or 0] if v]
        b = int((eff or {}).get("burnout", 0) or 0) + max(0, -int((eff or {}).get("shred", 0) or 0))           # 0.7.17: the late night's Burnout came with no word
        return " ".join(x for x in (("You gain " + ", ".join(out) + ".") if out else "", f"It also puts {b} Burnout card{'' if b == 1 else 's'} in your deck." if b else "") if x)

    def _show16(self, title, lines):
        """0.7.16 r2 (Dexter; hand play): a kept promise and a dream step used to answer only in the console, so the
        hours went and the window said nothing. notice_r2 is never stored in a save."""
        g = _gp()
        if g is not None and hasattr(g, "tell") and not self.auto:
            g.tell(self.me, title, [x for x in lines if x], menu_id="notice_r2")

    def _break(self, pc):
        if pc in self.live:
            self.live.remove(pc)
        self.broken.append(pc)
        pc["_week80"] = self.week
        if pc.get("coach"):
            self.coach_broken = True
            self.coach_left = max(0, self.coach_left - 1)
        self.apply(pc.get("break"), who=pc["who"])
        self.ticker.append(self.vl("promise_broken", pc["who"], name=self.nm(pc["who"])) or f"{self.nm(pc['who'])} waited for \"{pc['name']}\". You didn't come.")

    def week_close(self, week, me):
        self.visited.add(me.pos)
        for pc in [x for x in self.live if x["due"] <= week]:
            self._break(pc)
        if week == ACT_WEEKS[4][1]:
            self._word_kept(4)

    word_act, word_plus = 0, 0          # the act whose promises you all kept, and what that is worth at interviews in the next one

    def _word_kept(self, act):
        """0.8.0 step 3 (Gandor, Shakespeare's words): who kept every promise that came due in an act, two at least, gets +2 on
        every interview in the next act. It does not stack."""
        rl = RL.on()
        self.word_act = self.word_plus = 0
        if rl is None or not rl.is_on("kept_word"):
            return
        lo, hi = ACT_WEEKS[act]
        mine = lambda pile: [x for x in pile if lo <= x.get("_week80", 0) <= hi and not x.get("coach")]
        n = len(mine(self.kept))
        if n < int(rl.m["kept_word"]["least"]) or mine(self.broken):
            return
        plus = int(rl.m["kept_word"]["bonus"])
        if act < 4:
            self.word_act, self.word_plus = act, plus
        self._show16("You Kept Your Word", [f"{n} promises came due this act, and you kept them all. " +
                                            (f"People talk. +{plus} on every interview in Act {act + 1}." if act < 4 else "Nobody will forget it.")])

    def interview_bonus(self):
        b, self.interview = self.interview, 0
        return b + self.word_plus

    # ------------------------------------------------------------------ display
    def hud(self):
        people = "  ".join(f"{self.nm(c).split(' (')[0]} {self.close[c]:+d}" for c in self.cast)
        ms = self._ms()
        dream = f"{self.amb['name']} {self.milestone}/3" + (f" (next: {ms['name']})" if ms else "") if self.amb else ""
        out = f" PEOPLE  {people}\n DREAM   {dream}"
        if self.live:
            wk = self.week
            out += "\n PROMISES " + "; ".join(f"{p['name']} for {self.nm(p['who']).split(' (')[0]} ({'THIS WEEK' if p['due'] <= wk else 'by week ' + str(p['due'])}, {p['hours']}h)" for p in self.live)
        return out

    def label(self, act, payload, week):
        if act == "promise":
            due = "Do it this week" if payload["due"] <= week else f"Do it by week {payload['due']}"
            keep = payload.get("keep", {})
            short = self.nm(payload['who']).split(' (')[0]
            h = int(payload['hours'])
            out = f"A promise to {self.nm(payload['who'])}: {payload['name']}. {due}; it takes {h} hour{'' if h == 1 else 's'}."
            gain = ([f"+{keep['joy']} Joy"] if keep.get("joy") else []) + \
                   ([f"{short} feels closer to you"] if self.close.get(payload['who'], 0) < 5 else [])
            tired = max(0, -int(keep.get("shred") or 0)) + int(keep.get("burnout") or 0)         # 0.8.0 step 3 (Oracle): said before you say yes
            cost = f" It also puts {tired} Burnout card{'' if tired == 1 else 's'} in your deck." if tired else ""
            return out + (f" Keep it: {' and '.join(gain)}." if gain else f" {short} is already as close as can be.") + cost
        if act == "milestone":
            ms = payload["ms"]                    # r2: whole sentences (was "DREAM  See the Northern Lights: Go, 24h, $600")
            part = f" (part {payload['part']} of {payload['of']})" if payload["of"] > 1 else ""
            h = int(payload['hours'])
            cost = f" and costs ${payload['cash']:,}" if payload["cash"] else ""
            return (f"Your dream: {self.amb['name']}. The next step is \"{ms['name']}\"{part}. "
                    f"It takes {h} hour{'' if h == 1 else 's'}{cost}.")
        return act

    def blocked_note(self):
        ms = self._ms()
        if not ms:
            return ""
        ok, why = self._needs_ok(ms)
        if ok:
            cash = -int(ms.get("cash", 0)) // self._parts(ms) if ms.get("cash", 0) < 0 else 0
            if self.me is not None and self.me.cash < cash:
                return f" (Your dream's next step, {ms['name']}, needs ${cash:,} in cash.)"
            return ""
        return f" (Your dream's next step needs: {why}.)"

    # ------------------------------------------------------------------ ending
    def ending(self, money):
        e = self.d["ending"]
        say = self.say
        total = sum(self.close.values())
        band = "broke" if money < 2000 else "steady" if money < 15000 else "comfortable" if money < 40000 else "rich"
        ms = self.milestone
        f = set(self.flags)
        t = self.tune076
        full_min = t["full_table_min"] if t else 15
        won = False                               # 0.7.17: a winner gets their own ending, also after "Go with Sam"
        if RL.on() is not None:
            w = (getattr(_gp(), "PLAY", {}) or {}).get("win")
            won = bool(w and w[0] in ("You", getattr(self.me, "name", "You")))
        if ("followed_sam" in f or ("walked_out" in f and not (t and t["lwh_sam_only"]))) and not won:
            shape = "The Long Way Home"
        elif ms == 2 and "stayed_one_more" in f:
            shape = "Almost"
        elif band == "rich" and total >= 12 and ms >= 2:
            shape = "Rich and Loved"
        elif total >= full_min and ms >= 2:
            shape = "The Full Table"
        elif ms == 3 and band != "broke":
            shape = "The One Who Did It"
        elif band in ("rich", "comfortable") and total < 3 and ms <= 1:
            shape = "The Corner Office, Alone"
        elif band in ("broke", "steady") and total >= 10:
            shape = "The Good Neighbor"
        else:
            shape = "The Grind"
        sh = next(s for s in e["shapes"] if s["title"] == shape)
        say("")
        say("-" * 66)
        say(" THE LIFE")
        say("-" * 66)
        if self.amb:
            say(f" {self.amb['name']}: " + self.amb["ending_line"][str(ms)])
        for cid, c in self.cast.items():
            v = self.close[cid]
            key = max((int(k) for k in c["ending"] if int(k) <= v), default=min(int(k) for k in c["ending"]))
            say(" " + self._names_in(c["ending"][str(key)]))
        mb = e["money_bands"][band]
        say(" " + (mb.split(": ", 1)[1] if ": " in mb else mb))
        say("")
        say(f" {shape.upper()}")
        _ln = str(sh["line"])
        try:                                     # 0.7.11: the season can be 36 or 48 weeks, not always 24
            import grindline_play as _gpl
            _wk = int(((getattr(_gpl, "PLAY", {}) or {}).get("week")) or 24)
            _words = {24: "Twenty-four", 36: "Thirty-six", 48: "Forty-eight"}
            if _wk != 24:
                _ln = _ln.replace("Twenty-four weeks", (_words.get(_wk) or str(_wk)) + " weeks")
        except Exception:
            pass
        say(f" {_ln}")
        mem = [e["memory_lines"][x] for x in self.flags if x in e["memory_lines"]
               and not (x == "cosigned" and "cosign_settled" not in self.flags)][:3]   # GEM-09: no loan joke before Act 3
        if mem:
            say("")
            for m in mem:
                say(" - " + self._names_in(m))
        try:                                                 # 0.7.18: how the story came out, and the weeks after the win
            import grindline_play as _gpl
            r = getattr(_gpl, "R17", None)
            for ln in (r.get("story").last_page() if r is not None and r.get("story") is not None else []):
                say(" " + ln)
            _ks_end = r.get("keepsakes") if r is not None else None
            if _ks_end is not None and self.me is not None:
                for ln in _ks_end.ending_page_lines(self.me):
                    say(" " + ln)
            wall = r.get("city").last_page(r.gp.PLAY.get("me")) if r is not None and r.get("city") is not None else ""      # 0.9.1: the plaques
            two = r.get("finish").last_page(ms >= 3) if r is not None and r.get("finish") is not None else None
            climb = r.get("climb").last_page(r.gp.PLAY.get("me")) if r is not None and r.get("climb") is not None else ""      # 0.9.1: the bells
            for ln in (wall, climb):
                if ln:
                    say(""); say(" " + ln)
            if two:
                say(""); say(f" {two['headline']}. {two['under']}")
        except Exception:
            pass
        say("-" * 66)
        return shape


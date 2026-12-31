"""GRINDLINE deck system (GRL-07, Gandor's design in GRL_deck-system_GAN_v0.1.json, built by NetRunner).

Starter variants, Payday / Promotion / Act-end packs (keep 1 of 3, each Payday Pack brings a bill),
playable clutter, rival cards (steal / pay / sabotage / counter), movement cards and Barnaby Quill (the salesman),
the wandering salesman. Every player uses it; the human gets screens, the rivals use Gandor's bot rules
(gandor_grl_deck_sim.py). Its own dice, so with the deck off (--classic-deck) a season plays as before.
"""
import copy
import os
import random
import re
import grindline_board as _GB  # 0.7.5 board: size and road order come from grindline_squares.json
import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules
import grindline_skills080 as SK
import sys

try:
    import grindline_85_cards_engine as _G85
except ImportError:
    _G85 = None


def _gp():
    return sys.modules.get("grindline_play")


def _g076():
    """0.7.6 rules layer (grindline076.Game076) or None (legacy rules, tests that build a bare Deck)."""
    gp = _gp()
    return getattr(gp, "G076", None) if gp else None


def _set_menu(menu):
    gp = _gp()
    if gp and hasattr(gp, "set_menu"):
        gp.set_menu(menu)

RARITY_N = {"starter": 1, "common": 1, "uncommon": 2, "rare": 4, "path": 2}
PLAIN_IDS = ("st_standard", "st_split", "st_class", "shift_1", "shift_2", "shift_3", "shift_4", "shift_5", "study_1", "study_2")
RETIRABLE = ("st_standard", "st_split", "shift_1", "shift_2", "shift_3", "shift_4", "shift_5")
STARTER_PLAIN_094 = PLAIN_IDS + ("rest_1", "rest_2", "hustle_1", "network_1", "network_2", "reckless_1", "reckless_2")
PAYDAYS = (5, 26)
CLUTTER_NAMES = {"burnout": "Burnout", "hangry": "Hangry", "overdue_bill": "Overdue Bill", "chores": "Chores",
                 "couch_surfing": "Couch Surfing", "knockoff": "Counterfeit Watch, Loudly Ticking",
                 "parking_boot": "Parking Boot", "spam_inbox": "400 Unread Alerts", "jury_duty": "Civic Summons"}


_YOU_VERB = re.compile(r"\b([Yy]ou) (wave|drop|settle|pause|hand|admire|plan|trade|blink|bump|take|nudge|elbow|claim|own|roll|play|"
                       r"collect|pay|buy|sell|build|move|lose|gain|win|keep|get|walk|land)s\b")


def fix_you(line):
    """'You' in the middle of a sentence, and 'You's', read right."""
    if not line:
        return line
    line = line.replace("You's", "your").replace(" You ", " you ").replace(" You.", " you.").replace(" You,", " you,").replace(" You'", " you'")
    for a, b in (("You is", "You are"), ("you is", "you are"), ("you owes", "you owe"), ("you now calls", "you now call"), ("You owes", "You owe")):
        line = line.replace(a, b)
    # hand play, week 18: "You waves from Elmcrest Terrace as Sloane drops $25 into the rent slot"
    line = _YOU_VERB.sub(lambda m: f"{m.group(1)} {m.group(2)}", line)
    line = line.replace(". you ", ". You ").replace("! you ", "! You ")
    return line[:1].upper() + line[1:]


def money(v):
    return "-$" + format(-v, ",.0f") if v < 0 else "$" + format(v, ",.0f")


def _aim_words16(card):
    """0.7.16 r2: the one sentence of an aimed card that says what it does (for the Aim window)."""
    import re as _re
    t = _re.sub(r"^\s*\d+ hours?\.\s*", "", str(card.get("text") or "").strip())
    m = _re.match(r".+?[.!?](?=\s|$)", t)
    return (m.group(0) if m else t)[:150]


def _d6_words(pays):
    """[0, 0, 0, 0, 0, 300] -> '6 pays $300, the rest nothing.'"""
    bits = {}
    for i, v in enumerate(pays, 1):
        bits.setdefault(int(v), []).append(i)
    out = []
    for v, faces in sorted(bits.items(), reverse=True):
        if v:
            out.append(f"{faces[0]}{' to ' + str(faces[-1]) if len(faces) > 1 else ''} pays ${v:,}")
    return ", ".join(out) + (", the rest nothing." if 0 in bits else ".")


class Deck:
    def __init__(self, ddata, data, seed, say=print, ask=input, auto=False, use_062=True, use_85=None):
        self.use_062 = bool(use_062)
        self.use_85 = use_85
        if not self.use_062:
            ddata = copy.deepcopy(ddata)
            for _bk in ("starter", "common", "uncommon", "rare", "interaction", "movement"):
                ddata[_bk] = [c for c in ddata.get(_bk, []) if not c.get("exp_base_v2")]
            ddata["clutter_play"] = {k: v for k, v in ddata.get("clutter_play", {}).items() if not (isinstance(v, dict) and v.get("exp_base_v2"))}
        self.D, self.data = ddata, data
        self.rng = random.Random(seed * 977 + 3)
        self.say, self.auto = say, auto
        _raw = ask

        def _safe(prompt=""):
            try:
                return _raw(prompt)
            except EOFError:                      # input closed: take the default; stop if it stays closed
                _safe.eof = getattr(_safe, "eof", 0) + 1
                if _safe.eof > 50:
                    raise SystemExit("Input closed. The season stops here.")
                return ""
        self.ask = _safe
        self.pool = {k: [self.norm(c) for c in ddata[k]] for k in ("common", "uncommon", "rare")}
        self.movep = {r: [self.norm(c) for c in ddata.get("movement", []) if c["rarity"] == r] for r in ("common", "uncommon", "rare")}
        self.rivalp = {r: [self.norm(c) for c in ddata.get("interaction", []) if c["rarity"] == r] for r in ("common", "uncommon", "rare")}
        self.paths = [self.norm(c) for c in ddata.get("path", [])]
        self.cp = ddata.get("clutter_play", {})
        self._load_gem821_cards()
        self.players = []
        self.week = 0
        self.ticker = []
        self.log = []
        self.vance = 27
        self.vance_week = 0
        self.st = {}           # per player state
        self.peek_pending = False
        self.V = {}                    # Shakespeare's spoken layer (aimed, salesman), set by the play layer
        self.vrng = random.Random(seed * 59 + 13)   # voice picks never touch the game dice (Doc 12-17 12:40: 3D vs text drift)
        self.sname = ddata.get("salesman", {}).get("name", "Barnaby Quill, Purveyor").split(",")[0]

    def _deck85_enabled(self):
        """Bosun 15:55 PT save-safety flag: seasons saved before 0.9.3 keep their old deck."""
        if self.use_85 is not None:
            return bool(self.use_85)
        gp = _gp()
        play = getattr(gp, "PLAY", None) or {}
        if "deck_85" in play:
            return bool(play["deck_85"])
        return True

    def _act4_093_enabled(self):
        """Keep Step 2-only 0.9.3 saves exact (8/8 match) when act4_093 is False."""
        gp = _gp()
        play = getattr(gp, "PLAY", None) or {}
        if "act4_093" in play:
            return bool(play["act4_093"])
        if "deck_85" in play and not play["deck_85"]:
            return False
        return True

    def _mends_094_enabled(self):
        rl = RL.on()
        return bool(rl is not None and hasattr(rl, "mends_094") and rl.mends_094())

    def _load_gem821_cards(self):
        """P0_GEM-823 Step 2 v2: load all 85 honest base expansion cards when use_062 and deck_85 are enabled."""
        self.gem821_loaded = 0
        if not self.use_062 or not self._deck85_enabled() or _G85 is None:
            return
        here = os.path.dirname(os.path.abspath(__file__))
        cand = os.path.join(here, "data", "grindline_85_base_cards.json")
        if not os.path.isfile(cand):
            cand = os.path.join(here, "grindline_85_base_cards.json")
        if not os.path.isfile(cand):
            return
        pack = _G85.load_85_cards(cand)
        seen = {c.get("id") for r in ("common", "uncommon", "rare") for c in self.pool.get(r, [])}
        for raw in pack.get("cards", []):
            cid = raw.get("id")
            if not cid or cid in seen:
                continue
            seen.add(cid)
            rarity = raw.get("rarity", "common")
            if rarity not in self.pool:
                rarity = "common"
            self.pool[rarity].append(self.norm(raw))
            self.gem821_loaded += 1

    def _pool_for_act(self, tier, act=None, pack_tiers=None, is_pack=False):
        """Enforce Act gate only when the 85 cards are on; when off, match 0.9.2 exactly."""
        a = self.act(max(1, self.week)) if act is None else int(act)
        if not self._deck85_enabled():
            if is_pack:
                return ([c for c in self.pool[tier] if c["act"] <= a] if not pack_tiers else self.pool[tier]) or self.pool["common"]
            return self.pool[tier]
        cards = [c for c in self.pool.get(tier, []) if int(c.get("act", 1)) <= a]
        if cards:
            return cards
        return [c for c in self.pool.get("common", []) if int(c.get("act", 1)) <= a] or self.pool.get(tier, [])

    def _gem821_context(self, p, ctx):
        """Build 100%-wired runtime hook context for grindline_85_cards_engine.resolve_card_hooks()."""
        s = self.S(p)
        played = list(s.get("played") or [])
        tags = set(played)
        if not played:
            tags.add("first_this_week")
        if len(played) >= 4:
            tags.add("played_2_plus")
        if len(played) >= 6:
            tags.add("played_3_plus")
        if len(played) >= 2:
            tags.add("any_non_legacy")
        acts_set = {played[i] for i in range(0, len(played), 2)}
        if len(acts_set) >= 2:
            tags.add("distinct_categories")
        if "shift" in tags:
            tags.add("work")
        if "shift" in tags and "study" in tags:
            tags.add("work_and_study")
        if "shift" in tags and "study" in tags and "rest" in tags:
            tags.add("work_study_rest")
        if "rest" in tags or "network" in tags:
            tags.add("rest_or_social")
        board = (ctx.get("data") or self.data or {}).get("board_spaces") or []
        cur_name = ""
        if 0 <= getattr(p, "pos", -1) < len(board):
            cur_name = str(board[p.pos].get("name") or "")
        others = self._alive_others(p)
        rflags = set()
        if others:
            rflags.add("rival_present")
            max_cash = max(getattr(q, "cash", 0) for q in others)
            max_cred = max(getattr(q, "credentials", 0) for q in others)
            max_stand = max(getattr(q, "standing", 0) for q in others)
            if getattr(p, "cash", 0) < max_cash or getattr(p, "credentials", 0) < max_cred:
                rflags.add("trailing_rival")
            if any(getattr(q, "pos", -1) == getattr(p, "pos", -2) for q in others):
                rflags.add("rival_same_square")
            if max_stand > getattr(p, "standing", 0):
                rflags.add("rival_ahead_clout")
        deeds_n = len(getattr(p, "deeds", {}) or {})
        owned_counts = {
            "owned_properties": deeds_n,
            "passive_income": int(max(0, getattr(p, "passive_weekly", 0)) // 50),
            "standing_tier": int(max(0, getattr(p, "standing", 0)) // 5),
            "cash_reserves": int(max(0, getattr(p, "cash", 0)) // 1000),
            "high_credentials": 1 if getattr(p, "credentials", 0) >= 60 else 0,
            "high_joy": 1 if getattr(p, "bonus_joy", 0) >= 10 else 0,
        }
        if self._act4_093_enabled():
            try:
                import grindline_act4_093 as _A4
                mw = int(((self.data or {}).get("meta") or {}).get("max_weeks") or 24)
                active_boss = _A4.get_boss_id(self.week, mw) or ""
            except ImportError:
                active_boss = ""
        else:
            boss_map = {
                15: "promotion_review", 18: "tax_ledger_audit", 20: "property_building_crisis",
                22: "market_shock", 23: "rival_showdown", 26: "tax_ledger_audit",
                30: "property_building_crisis", 32: "market_shock", 35: "rival_showdown",
            }
            active_boss = boss_map.get(self.week, "")
        return {
            "week": self.week,
            "prev_tags": tags,
            "current_square_name": cur_name,
            "rival_present": bool(others),
            "rival_flags": rflags,
            "owned_counts": owned_counts,
            "active_boss_week": active_boss,
        }

    def _apply_gem821_hooks(self, p, card, ctx):
        """Apply triggered 5-hook bonuses: $10/pt overflow Clout, named cash book, and owner-guarded toast."""
        if not card.get("gem821") or _G85 is None:
            return 0
        res = _G85.resolve_card_hooks(card, self._gem821_context(p, ctx))
        n_hooks = int(res.get("hook_count", 0))
        if n_hooks <= 0:
            return 0
        scale = max(1, int(res.get("asset_scale_value", 0)))
        bonus_cash = 50 * n_hooks * min(scale, 3)
        if not self._act4_093_enabled():
            p.cash += bonus_cash
            p.standing = min(30, p.standing + n_hooks)
            return n_hooks
        old_st = int(getattr(p, "standing", 0) or 0)
        new_st = min(30, old_st + n_hooks)
        paid_clout = new_st - old_st
        overflow_clout = n_hooks - paid_clout
        overflow_cash = overflow_clout * 10
        total_cash = bonus_cash + overflow_cash
        p.cash += total_cash
        p.standing = new_st
        if self.show(p):
            who = "Your" if getattr(p, "human", False) else f"{p.name}'s"
            parts = [f"+${total_cash}"]
            if paid_clout > 0:
                parts.append(f"+{paid_clout} Clout")
            elif overflow_cash > 0:
                parts.append(f"Clout cap +${overflow_cash}")
            self.say(f"{who} bonus ({card.get('name', 'Card')}): {', '.join(parts)}.")
        return n_hooks

    def vl(self, *keys, **kw):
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
            return node.format(you="you", **kw)
        except (KeyError, IndexError):
            return ""

    # ---------- cards ----------
    def norm(self, c):
        c = copy.deepcopy(c)
        t = c.get("type")
        if t in ("rival", "move"):
            return c
        if t == "study" and "cred" in c:
            c["type"] = "perk"                      # a study card that names its own Credentials plays as itself
        if c.get("skip_week"):
            c["type"] = "skip"                      # a whole week: played first, takes every hour
            return c
        if c.get("change_path") or c.get("tier_jump"):
            c["type"] = "perk"
        if c.get("spend_remaining_hours"):
            c["hours"] = c.get("min_hours", 6)
        if c.get("hours", 4) <= 0 and c["type"] in ("hustle", "network", "reckless", "rest", "study"):
            c["type"] = "perk"
        if c["type"] == "reckless":
            c["type"] = "perk"                      # the engine's reckless adds 4 hidden hours; these cards say their hours
        return c

    def S(self, p):
        if id(p) not in self.st:
            self.st[id(p)] = {"played": [], "aimed_week": 0, "last_target": None, "ooo": 0, "shield_from": set(),
                              "hours_next": 0, "interview": 0, "interview_auto": False, "pay_mult": 1.0,
                              "std_bonus": 0, "rent_delta": 0, "hand": 0, "delayed": [], "toll": 0,
                              "no_hangry": 0, "tip_used": False, "dealt": 0, "skip": 0}
        return self.st[id(p)]

    def human(self, p):
        return getattr(p, "human", False)

    def show(self, p):
        return self.human(p) and not self.auto

    def nm(self, p):
        return "You" if self.human(p) else p.name.split()[0]

    def val(self, c):
        if c.get("type") == "move":
            return 5.5
        if c.get("type") == "rival":
            return 6.0 if c.get("aim") != "counter" else 5.0
        return (c.get("cash", 0) / 80.0 + c.get("clout", 0) * 0.8 + c.get("joy", 0) * 0.6 + c.get("shred", 0) * 4 + c.get("cred", 0) * 0.7
                + c.get("bonus_hours", 0) * 1.5 + c.get("passive_weekly", 0) / 20.0 + (c.get("pay_mult", 1) - 1) * 12 + c.get("draw", 0) * 3
                - c.get("burnout_cost", 0) * 3)

    def act(self, week):
        return min(4, 1 + (week - 1) // 6)

    # ---------- setup ----------
    def setup(self, players):
        self.players = players
        raw_st = list(self.D["starter"])
        if not self.use_062 or len(raw_st) <= 7:
            starter = [self.norm(c) for c in raw_st]
            for p in players:
                keep = [c for c in p.deck if c.get("type") not in ("shift", "study")]
                p.deck = keep + [copy.deepcopy(c) for c in starter]
                self.rng.shuffle(p.deck)
        else:
            sh_pool = [c for c in raw_st if c.get("type") == "shift"]
            st_pool = [c for c in raw_st if c.get("type") == "study"]
            for p in players:
                keep = [c for c in p.deck if c.get("type") not in ("shift", "study")]
                picked = self.rng.sample(sh_pool, min(5, len(sh_pool))) + self.rng.sample(st_pool, min(2, len(st_pool)))
                p.deck = keep + [self.norm(c) for c in picked]
                self.rng.shuffle(p.deck)

    def week_open(self, week):
        self.week = week
        if self.vance_week != week:
            self.vance_week = week
            self.vance = _GB.BOARD.step(self.vance, self.rng.randint(1, 6))
        for p in self.players:
            s = self.S(p)
            s["played"] = []
            s["dealt"] = 0
            due = [d for d in s["delayed"] if d[0] <= week]
            for d in due:
                p.add_clutter(d[1])
                s["delayed"].remove(d)
                if self.show(p):
                    self.ticker.append(f"The bill from 'Put It on the Card' arrived. It brought friends.")
            self._late_fees(p, week)

    def _late_fees(self, p, week):
        """Gandor 12-17: an Overdue Bill left in your deck costs +$20 a week, up to $100 a bill."""
        fee = 0
        for c in p.deck + p.discard + p.hand:
            if c.get("id") != "overdue_bill":
                continue
            if "_since" not in c:
                c["_since"], c["_late"] = week, 0         # the week it arrived is free
                continue
            f = min(20, 100 - c["_late"])
            if f > 0:
                c["_late"] += f
                fee += f
        if fee:
            p.cash -= fee
            if self.show(p):
                self.ticker.append(f"Late fees on your overdue bills: ${fee}. Pay It (from your hand) stops them.")
                if RL.on() is not None:                 # 0.7.17: say it on the Monday it is taken
                    line = f"${fee} late fee taken: you still have an Overdue Bill in your deck. Play it and pay $120 to stop the fee."
                    self.say(" " + line)
                    gp = _gp()
                    if gp and hasattr(gp, "record_event"):
                        gp.record_event(p, {"type": "event", "kind": "late_fee", "amount": fee, "caption": line})

    def hand_bonus(self, p):
        return self.S(p)["hand"]

    def hours_mod(self, p):
        s = self.S(p)
        h, s["hours_next"] = s["hours_next"], 0
        return h

    # ---------- packs ----------
    def _resting(self, p, week=None):
        """0.8.0 step 3 (Gandor): the ids this seat turned down twice, for six weeks. Empty under older rules."""
        rl = RL.on()
        if p is None or rl is None or not rl.is_on("deal_sheet_rests"):
            return set()
        no, w = self.S(p).get("said_no") or {}, self.week if week is None else week
        return {k for k, v in no.items() if v[0] >= int(rl.m["deal_sheet_rests"]["times"]) and w - v[1] <= int(rl.m["deal_sheet_rests"]["weeks"])}

    def _said_no(self, p, opts, kept):
        rl = RL.on()
        if rl is None or not rl.is_on("deal_sheet_rests"):
            return
        no = self.S(p).setdefault("said_no", {})
        for c in opts:
            k = c.get("id")
            if any(c is q for q in kept):
                no.pop(k, None)
            else:
                n, w = no.get(k) or (0, 0)
                if n >= int(rl.m["deal_sheet_rests"]["times"]):
                    n = 0                                    # it has rested; two more times
                no[k] = (n + 1, self.week)

    def _plain_pay(self, p, c):
        """What a plain card earns in direct cash and its hours, for the window that asks to retire one."""
        if c.get("type") == "shift" or c.get("id") in RETIRABLE:
            pay, h = int(self.shift_pay(p, c, p.path["shift_pay"][p.tier - 1])), int(self.shift_hours(c, p.path["shift_hours"][p.tier - 1]))
            return pay, max(1, h)
        if c.get("type") == "reckless":
            return max(0, int(c.get("cash", 0) or 0)), max(1, int(c.get("hours", 4) or 4) + 4)
        return max(0, int(c.get("cash", 0) or 0)), max(1, int(c.get("hours", 4) or 4))

    def _card_meter_full(self, p, c):
        """(True, label) when a non-clutter card's meter is already full (GEM-824 Addendum 1)."""
        if not isinstance(c, dict) or c.get("type") == "clutter" or c.get("id") in CLUTTER_NAMES:
            return False, ""
        rl = RL.on()
        t = c.get("type")
        cred_room = int(rl.room(p, "cred")) if (rl is not None and hasattr(rl, "room")) else max(0, 100 - int(getattr(p, "credentials", 0) or 0))
        clout_room = int(rl.room(p, "clout")) if (rl is not None and hasattr(rl, "room")) else max(0, 30 - int(getattr(p, "standing", 0) or 0))
        joy_room = int(rl.room(p, "joy")) if (rl is not None and hasattr(rl, "room")) else max(0, 25 - int(getattr(p, "bonus_joy", 0) or 0))
        has_cash = int(c.get("cash", 0) or 0) > 0 or float(c.get("pay_mult", 1.0) or 1.0) != 1.0
        if t == "study" or (int(c.get("cred", 0) or 0) > 0 and not has_cash and not c.get("clout") and not c.get("joy")):
            if cred_room <= 0:
                return True, "Credentials full"
        if t == "network" or (t != "shift" and int(c.get("clout", 0) or 0) > 0 and not has_cash and not c.get("cred") and not c.get("joy")):
            if clout_room <= 0:
                return True, "Clout full"
        if t == "rest" or (t != "shift" and int(c.get("joy", 0) or 0) > 0 and not has_cash and not c.get("clout") and not c.get("cred")):
            if joy_room <= 0:
                return True, "Joy full"
        return False, ""

    def _is_retirable_plain_094(self, p, c):
        """GEM-824 Addendum 1: any plain earner card (including starter Burnout cards) and cards whose meter is full."""
        if not isinstance(c, dict) or c.get("type") == "clutter" or c.get("id") in CLUTTER_NAMES:
            return False
        if c.get("kind") == "keepsake" or str(c.get("id") or "").startswith("ks_"):
            return False
        if c.get("cc_rare") or c.get("rarity") in ("rare", "path", "role"):
            return False
        if self._card_meter_full(p, c)[0]:
            return True
        if c.get("id") in RETIRABLE:
            return True
        if (c.get("rarity") == "starter" or c.get("id") in STARTER_PLAIN_094) and (
            c.get("type") in ("shift", "hustle", "reckless")
            or int(c.get("cash", 0) or 0) > 0
            or int(c.get("burnout_cost", 0) or 0) > 0
            or c.get("clutter") == "burnout"
        ):
            return True
        return False

    def _draw_opts(self, week, tiers=None, counter=False, p=None):
        act = self.act(week)
        rest = self._resting(p)
        opts = []
        kinds = {"rival": 0, "move": 0}
        tries = 0
        n_want = 4 if (self.use_062 and not tiers) else (len(tiers) if tiers else 3)
        while len(opts) < n_want and tries < 80:
            tries += 1
            i = len(opts)
            if tiers:
                tier = tiers[i]
            else:
                r = self.rng.random()
                tier = "common" if r < 0.70 else ("uncommon" if r < 0.95 else "rare")
            cands = self._pool_for_act(tier, act, pack_tiers=tiers, is_pack=True)
            if counter and i == 2:
                cands = [c for r in ("common", "uncommon", "rare") for c in self.rivalp.get(r, []) if c.get("aim") == "counter"] or cands
            elif not tiers:
                if self.rng.random() < 0.20 and self.movep.get(tier) and not kinds["move"]:
                    cands = [c for c in self.movep[tier] if c["act"] <= act] or cands
                elif self.rng.random() < 0.25 and self.rivalp.get(tier) and not kinds["rival"]:
                    cands = [c for c in self.rivalp[tier] if c["act"] <= act] or cands
            if rest:
                cands = [x for x in cands if x.get("id") not in rest] or cands
            c = copy.deepcopy(self.rng.choice(cands))
            t = c.get("type")
            if any(o["id"] == c["id"] for o in opts) or (t in kinds and kinds[t] and not (counter and i == 2)):
                continue                                    # no duplicates; one rival and one movement card a pack
            if t in kinds:
                kinds[t] += 1
            opts.append(c)
        return opts

    def packs(self, p, week):
        """v0.2: packs queue and one opens per week, so nothing is swallowed."""
        s = self.S(p)
        if s["toll"] < week:
            s["toll"] = 0                                # Toll Road ends when your next turn starts
        q = s.setdefault("queue", [])
        if week % 3 == 0:
            q.append(("payday", week))
        if self.act(week + 1) != self.act(week):         # an act's last week: 6, 12, 18 of 24; 9, 18, 27 of 36
            q.append(("actend", week))
        if not q:
            return
        kind, wk = q.pop(0)
        if kind == "payday":
            opts = self._draw_opts(week, p=p)
            bill = self.rng.choice(("overdue_bill", "chores"))
            keep = 2 if self._is_last(p) else 1          # 0.7.12 Gandor fix 3 (Clock): last place keeps two
            self._offer(p, opts, f"Payday Pack, week {wk}", retire_plain=True, bill=bill, keep=keep)
        elif kind == "actend":
            first = not self.S(p).get("had_actend")
            self.S(p)["had_actend"] = True
            opts = self._draw_opts(week, ("uncommon", "uncommon", "uncommon", "rare") if self.use_062 else ("uncommon", "uncommon", "rare"), counter=first, p=p)
            self._offer(p, opts, f"End-of-Act Pack, Act {self.act(wk)}")
        elif kind == "promo":
            have = {c.get("id") for c in p.deck + p.discard + p.hand}
            mine = [c for c in self.paths if c.get("path") == p.path_id and c.get("id") not in have]   # GEM-09 (Tally): no path card you already own
            g = _g076()
            roles = []
            if g is not None and g.roles is not None:          # 0.7.6: unlocked role cards first (Clock GEM-58)
                own = set(g.roles.owned_ids(p))
                roles = [g.roles.engine_card(c) for c in g.roles.unlocked(p, week) if c["id"] not in own][-3:]
            _r80 = self._resting(p)
            if _r80:
                mine = [c for c in mine if c.get("id") not in _r80]
                roles = [c for c in roles if c.get("id") not in _r80]
            if mine or roles:
                fill = [copy.deepcopy(c) for c in self.rng.sample(mine, min(3, len(mine)))] if mine else []
                opts = (list(reversed(roles)) + fill)[:3]
                self._offer(p, opts, "Promotion Pack")

    def promo(self, p):
        self.S(p).setdefault("queue", []).append(("promo", self.week))
        if self.show(p):
            self.say(" A Promotion Pack is waiting for you; it opens next week.")

    def _is_last(self, p):
        """True when this seat is last in net worth (two or more seats still playing)."""
        gp = sys.modules.get("grindline_play")
        if getattr(gp, "G076", None) is None:          # the 0.7.6+ rules only; legacy and the 0.6.0 baseline keep one
            return False
        play = getattr(gp, "PLAY", {}) or {}
        seats = [q for q in (play.get("players") or []) if not getattr(q, "bankrupt", False)]
        if len(seats) < 2 or p not in seats:
            return False
        try:
            pr, dd = play.get("prices") or {}, play.get("deeds_by_id") or {}
            return min(seats, key=lambda q: q.net_worth(pr, dd)) is p
        except Exception:
            return min(seats, key=lambda q: getattr(q, "cash", 0)) is p

    def _deck_size(self, p):
        return len(p.deck) + len(p.discard) + len(p.hand)

    def _offer(self, p, opts, title, retire_plain=False, bill=None, keep=1):
        if not self.show(p):
            ranked = sorted(opts, key=lambda c: self._bot_pick_val(p, c), reverse=True)
            for best in ranked[:max(1, keep)]:
                p.add_card_to_deck(best)
            self._said_no(p, opts, ranked[:max(1, keep)])
            if bill:
                p.add_clutter(bill)
            if retire_plain:
                self._retire_bot(p)
            return
        self.say("")
        _k = "keep two (you're in last place)" if keep >= 2 else "keep one"
        _nw = {3: "three", 4: "four", 5: "five"}.get(len(opts), str(len(opts)))
        _bill_words = {"overdue_bill": " It comes with an Overdue Bill: it costs you $20 every week until you play it and pay $120.",
                       "chores": " It comes with a Chores card: play it and spend 3 hours to clear it."}.get(bill, "")
        self.say(f" {title}  Reveal {_nw}, {_k}." + (f" It comes with a bill: {CLUTTER_NAMES[bill]} goes into your deck." if bill else ""))
        _can_skip94 = bool(bill is not None and self._mends_094_enabled())
        for i, c in enumerate(opts, 1):
            self.say(f"   {i}. [{c['rarity']}] {c['name']}: {c.get('text', '')}")
        if _can_skip94:
            self.say("   0. Take none (the bill still comes).")
        _pack_opts = [{
            "key": str(i),
            "label": f"{c['name']} ({c['rarity']})",
            "cost": f"{c.get('hours', 0)}h" if c.get("hours") else "0h",
            "effect": c.get("text", ""),
            "button_label": f"{c['name']} [{c['rarity']}] · {c.get('text', '')}",
            "disabled": False,
            "disabled_reason": None,
            "card_id": c.get("id", ""),
        } for i, c in enumerate(opts, 1)]
        if _can_skip94:
            _pack_opts.append({
                "key": "0",
                "label": "Take none",
                "cost": "",
                "effect": "The bill still comes",
                "button_label": "Take none (the bill still comes)",
                "category": "leave",
                "disabled": False,
                "disabled_reason": None,
            })
        _set_menu({
            "id": "deck_pack",
            "title": title,
            "subtitle": f"Reveal {_nw}, {_k}." + (_bill_words or (f" Comes with {CLUTTER_NAMES[bill]}." if bill else "")),
            "input_mode": "buttons",
            "options": _pack_opts,
        })
        pick = None
        _took_none = False
        try:
            while pick is None and not _took_none:
                _prompt94 = f" Keep which (1-{len(opts)}, or 0 for none)? " if _can_skip94 else f" Keep which (1-{len(opts)})? "
                a = self.ask(_prompt94).strip()
                if _can_skip94 and a.lower() in ("0", "n", "none"):
                    _took_none = True
                elif a.isdigit() and 1 <= int(a) <= len(opts):
                    pick = opts[int(a) - 1]
                elif a == "":
                    pick = opts[0]
        finally:
            _set_menu(None)
        if _took_none:
            _kept80 = []
            self.log.append((self.week, f"You took none from the {title.split(' (')[0].title()}."))
            self.say("   You take none of them.")
        else:
            p.add_card_to_deck(pick)
            self.log.append((self.week, f"You kept {pick['name']} from the {title.split(' (')[0].title()}."))
            self.say(f"   {pick['name']} goes into your deck.")
            _kept80 = [pick]
        if keep >= 2 and not _took_none:                # 0.7.12: last place picks a second card from the rest
            rest = [c for c in opts if c is not pick]
            if rest:
                _pack_opts2 = [{"key": str(i), "label": f"{c['name']} ({c['rarity']})",
                                "cost": f"{c.get('hours', 0)}h" if c.get("hours") else "0h", "effect": c.get("text", ""),
                                "button_label": f"{c['name']} [{c['rarity']}] · {c.get('text', '')}", "disabled": False,
                                "disabled_reason": None, "card_id": c.get("id", "")} for i, c in enumerate(rest, 1)]
                if _can_skip94:
                    _pack_opts2.append({"key": "0", "label": "Take none", "cost": "", "effect": "The bill still comes",
                                        "button_label": "Take none", "category": "leave", "disabled": False, "disabled_reason": None})
                _set_menu({
                    "id": "deck_pack", "title": title, "subtitle": "Last place keeps a second card. Pick one more.",
                    "input_mode": "buttons",
                    "options": _pack_opts2,
                })
                for i, c in enumerate(rest, 1):
                    self.say(f"   {i}. [{c['rarity']}] {c['name']}: {c.get('text', '')}")
                if _can_skip94:
                    self.say("   0. Take none.")
                pick2 = None
                _skip2 = False
                try:
                    while pick2 is None and not _skip2:
                        a = self.ask(f" Last place keeps a second card. Which (1-{len(rest)})? ").strip()
                        if _can_skip94 and a.lower() in ("0", "n", "none"):
                            _skip2 = True
                        elif a.isdigit() and 1 <= int(a) <= len(rest):
                            pick2 = rest[int(a) - 1]
                        elif a == "":
                            pick2 = rest[0]
                finally:
                    _set_menu(None)
                if pick2 is not None:
                    p.add_card_to_deck(pick2)
                    _kept80.append(pick2)
                    self.log.append((self.week, f"You kept {pick2['name']} too (last place keeps two)."))
                    self.say(f"   {pick2['name']} goes into your deck too.")
        self._said_no(p, opts, _kept80)
        if bill:
            p.add_clutter(bill)
        _rl94 = RL.on()
        _floor94 = int(((_rl94.gm094 or {}).get("retire_deck_floor") if (_rl94 is not None and self._mends_094_enabled()) else None) or 12)
        if retire_plain and self._deck_size(p) > _floor94:
            if self._mends_094_enabled():
                plain = [c for c in p.deck + p.discard if self._is_retirable_plain_094(p, c)]
                plain.sort(key=lambda c: (self._plain_pay(p, c)[0] / self._plain_pay(p, c)[1], self._plain_pay(p, c)[0], str(c.get("name", ""))))
                seen_k = set()
                choices = []
                for c in plain:
                    ck = (c.get("id"), c.get("name"))
                    if ck not in seen_k:
                        seen_k.add(ck)
                        choices.append(c)
                if choices:
                    _p80, _h80 = self._plain_pay(p, choices[0])
                    _earn80 = (f"Listed lowest pay per hour first ({choices[0]['name']}: "
                               f"It earns ${_p80:,} for {_h80} hours, ${_p80 / _h80:,.0f}/h, lowest pay per hour). ")
                    ret_opts = []
                    for idx_c, c in enumerate(choices, 1):
                        cpay, chrs = self._plain_pay(p, c)
                        bcnt = int(c.get("burnout_cost", 0) or 0) + (1 if c.get("clutter") == "burnout" else 0)
                        m_full, m_tag = self._card_meter_full(p, c)
                        tags = [f"${cpay / chrs:,.0f}/h"]
                        if idx_c == 1:
                            tags.append("lowest pay per hour")
                        if bcnt:
                            tags.append(f"adds {bcnt} Burnout")
                        if m_full and m_tag:
                            tags.append(m_tag)
                        eff_s = f"${cpay:,} for {chrs} hours ({', '.join(tags)})"
                        ret_opts.append({
                            "key": str(idx_c),
                            "label": f"Retire {c['name']}",
                            "cost": f"{chrs}h",
                            "effect": eff_s,
                            "button_label": f"Retire {c['name']} · {eff_s}",
                            "disabled": False,
                            "disabled_reason": None,
                        })
                    ret_opts.append({
                        "key": "",
                        "label": "Keep All",
                        "cost": "",
                        "effect": "",
                        "button_label": "Keep All",
                        "category": "leave",
                        "disabled": False,
                        "disabled_reason": None,
                    })
                    _set_menu({
                        "id": "deck_retire_plain",
                        "title": "Retire a Plain Card?",
                        "subtitle": (f"Remove one plain card from your deck for good? {_earn80}"
                                     "A smaller deck brings your best cards round more often."),
                        "input_mode": "buttons",
                        "options": ret_opts,
                    })
                    try:
                        a = self.ask(f" Retire which plain card (1-{len(choices)}, or Enter/n to keep all)? ").strip().lower()
                    finally:
                        _set_menu(None)
                    chosen_ret = None
                    if a.isdigit() and 1 <= int(a) <= len(choices):
                        chosen_ret = choices[int(a) - 1]
                    elif a.startswith("y"):
                        chosen_ret = choices[0]
                    if chosen_ret is not None:
                        for pile in (p.discard, p.deck):
                            if chosen_ret in pile:
                                pile.remove(chosen_ret)
                                break
                        self.say(f"   Retired {chosen_ret['name']}.")
            else:
                plain = [c for c in p.deck + p.discard if c.get("id") in RETIRABLE]
                _earn80 = ""
                if plain and RL.on() is not None and RL.on().is_on("weakest_plain"):
                    plain.sort(key=lambda c: self._plain_pay(p, c)[0] / self._plain_pay(p, c)[1])
                    _p80, _h80 = self._plain_pay(p, plain[0])
                    _earn80 = f"It earns ${_p80:,} for {_h80} hours, the least of your plain shifts. "
                if plain:
                    _set_menu({
                        "id": "deck_retire_plain",
                        "title": "Retire a Plain Card?",
                        "subtitle": (f"Remove one {plain[0]['name']} from your deck for good? {_earn80}"
                                     "A smaller deck brings your best cards round more often."),     # r2: say why
                        "input_mode": "buttons",
                        "options": [
                            {"key": "y", "label": f"Retire {plain[0]['name']}", "cost": "", "effect": "Trim deck", "button_label": f"Retire {plain[0]['name']}", "disabled": False, "disabled_reason": None},
                            {"key": "n", "label": "Keep It", "cost": "", "effect": "", "button_label": "Keep It", "disabled": False, "disabled_reason": None},
                        ],
                    })
                    try:
                        a = self.ask(f" Retire a plain {plain[0]['name']} from your deck for good? (y/n) ").strip().lower()
                    finally:
                        _set_menu(None)
                    if a.startswith("y"):
                        for pile in (p.discard, p.deck):
                            if plain[0] in pile:
                                pile.remove(plain[0])
                                break
                        self.say("   Retired.")

    def _bot_pick_val(self, p, c):
        """GRL-09, Master only: the clout shark wants counters (1.6x with none held, 1.3x with one)."""
        v = self.val(c)
        tune = getattr(sys.modules.get("grindline_play"), "TUNE", {}) or {}
        if tune.get("diff") == "master" and p.cfg.get("risk_bias") == "clout" and c.get("type") == "rival" and c.get("aim") == "counter":
            held = sum(1 for x in p.deck + p.discard + p.hand if x.get("type") == "rival" and x.get("aim") == "counter")
            v *= 1.6 if held == 0 else (1.3 if held == 1 else 1.0)
        return v

    def _retire_bot(self, p):
        _rl94 = RL.on()
        _floor94 = int(((_rl94.gm094 or {}).get("retire_deck_floor") if (_rl94 is not None and self._mends_094_enabled()) else None) or 12)
        if self._deck_size(p) <= _floor94:
            return
        if self._mends_094_enabled():
            cands = [
                c for pile in (p.discard, p.deck) for c in pile
                if (c.get("id") in RETIRABLE or (c.get("rarity") == "starter" and c.get("type") == "shift")
                    or (self._is_retirable_plain_094(p, c) and self._card_meter_full(p, c)[0]))
            ]
            if not cands:
                return
            cands.sort(key=lambda c: (self._plain_pay(p, c)[0] / self._plain_pay(p, c)[1], self._plain_pay(p, c)[0]))
            target = cands[0]
            for pile in (p.discard, p.deck):
                if target in pile:
                    pile.remove(target)
                    return
            return
        for pile in (p.discard, p.deck):
            for i, c in enumerate(pile):
                if c.get("id") in RETIRABLE:
                    pile.pop(i)
                    return

    # ---------- conditions and engine seams ----------
    def cond_ok(self, p, cond):
        if not cond:
            return True
        s = self.S(p)
        if "played_type_this_week" in cond and cond["played_type_this_week"] not in s["played"]:
            return False
        if cond.get("payday_week") and self.week % 4 != 0:
            return False
        if "clutter_in_deck_at_least" in cond and p.count_clutter() < cond["clutter_in_deck_at_least"]:
            return False
        return True

    def eff(self, p, card):
        """The card as it applies right now: conditional parts dropped when their condition fails."""
        c = dict(card)
        if "if" in c and not self.cond_ok(p, c["if"]):
            if c["id"] == "c_doubleback":
                c.pop("cash", None)
            elif c["id"] == "c_holiday":
                c.pop("pay_mult", None)
            elif c["id"] == "c_bath":
                c.pop("shred", None)
            else:
                for k in ("cash", "pay_mult", "shred"):
                    c.pop(k, None)
        elif c.get("id") == "c_bath":
            c.pop("joy", None)                     # shred when 2+ clutter, otherwise joy
        if "if_not" in c:
            cond = c["if_not"]
            if "played_type_this_week" in cond and cond["played_type_this_week"] in self.S(p)["played"]:
                c.pop("burnout_cost", None)
        return c

    def shift_hours(self, card, shift_h):
        return max(2, shift_h + card.get("hours_delta", 0))

    def shift_pay(self, p, card, base_pay):
        c = self.eff(p, card)
        s = self.S(p)
        pay = base_pay
        if c.get("tier1_pay"):
            pay = p.path["shift_pay"][0]
        pay = int(pay * c.get("pay_mult", 1.0) * s["pay_mult"]) + c.get("cash", 0)
        if c.get("id") == "st_standard":
            pay += s["std_bonus"]
        g = _g076()
        if g is not None:
            pay += g.shift_bonus(p, pay)            # 0.7.6 role card; 0.7.7 rival pay by difficulty
        return pay

    def study_mod(self, card, c_h, tuition):
        if card.get("hours_mult"):
            c_h = max(2, int(round(c_h * card["hours_mult"])))
        if card.get("tuition_mult"):
            tuition = int(round(tuition * card["tuition_mult"]))
        return c_h, tuition

    def interview_mod(self, p, roll, bonus, next_t):
        s = self.S(p)
        if s["interview_auto"]:
            s["interview_auto"] = False
            if self.show(p):
                self.say(" The recruiter already told them yes.")
            return 20
        if s["interview"]:
            adj, s["interview"] = s["interview"], 0
            if roll not in (1, 20):
                roll = max(2, min(19, roll + adj))
        return roll

    def rent_delta(self, p):
        return self.S(p)["rent_delta"]

    def toll(self, owner):
        t = self.S(owner)["toll"]                        # from the play until the owner's next turn, so rivals who
        return 2.0 if t and t >= self.week - 1 else 1.0  # already moved this week pay double next week

    def no_hangry(self, p):
        return self.S(p)["no_hangry"] == self.week

    # ---------- the human's hand ----------
    def extend(self, p, candidates, rem, used, max_spendable, hours, hours_spent):
        s = self.S(p)
        for idx, card in enumerate(p.hand):
            if id(card) in used:
                continue
            t = card.get("type")
            if t == "rival" and card.get("aim") != "counter":
                if s["aimed_week"] == self.week:
                    continue
                ch = card.get("hours", 0)
                if rem >= ch:
                    s.setdefault("_aim_paid", {})[id(card)] = ch
                    candidates.append((4.0, idx, "aim", card, ch, 0))
                elif self._leader_target_free(p):
                    s.setdefault("_aim_paid", {})[id(card)] = 0
                    candidates.append((4.0, idx, "aim", card, 0, 0))
            elif t == "clutter":
                k = card.get("id")
                cp = self.cp.get(k) or ({"hours": 1} if k == "knockoff" else None)
                if not cp:
                    continue
                ch = cp.get("hours", 0)
                cc = cp.get("cash", 0)
                if rem >= ch and p.cash >= cc:
                    candidates.append((1.0, idx, "clutter", card, ch, cc))
            elif t == "skip":
                if hours_spent == 0 and rem >= hours:
                    candidates.append((0.5, idx, "skip", card, hours, max(0, -card.get("cash", 0))))
        r17 = getattr(_gp(), "R17", None)
        if r17 is not None and r17.get("story") is not None:          # 0.7.18 (Dexter): The Poach was gone for nothing in week 1
            candidates[:] = [c for c in candidates if not (isinstance(c[3], dict) and self.jump_needs(p, c[3]))]

    def jump_needs(self, p, card):
        """Why a card that lifts you a tier would do nothing now ("Needs 15 Credentials"), or ""."""
        if not card.get("tier_jump") or p.tier >= 6:
            return ""
        gp = _gp()
        data = gp.PLAY.get("data") or self.data
        w = int(((data["meta"].get("rules_060") or {}).get("tier_open_week") or {}).get(str(p.tier + 1), 0) or 0)
        nt = data["tiers"][p.tier]
        m = p.meters(data, gp.PLAY.get("prices") or {}, gp.PLAY.get("deeds_by_id") or {})
        if p.credentials < nt.get("cred_floor", 0):
            return f"Needs {nt['cred_floor']} Credentials"
        if m["clout"] < nt.get("clout_floor", 0):
            return f"Needs {nt['clout_floor']} Clout"
        return f"Opens in week {w}" if self.week < w else ""

    def _leader_target_free(self, p):
        others = self._alive_others(p)
        if not others:
            return False
        lead = max(others, key=self._score)
        s = self.S(p)
        elig = [q for q in others if q is not s["last_target"]] or others
        return lead in elig

    def label(self, p, act, card, ch, cc, shift_pay, payload=None):
        if act == "clutter":
            k = card.get("id")
            if k == "knockoff":
                return f"Sell the {card.get('name', 'watch')} back to someone: 1h, shred it, +$20 (+$40 if a rival is on your space)"
            cp = self.cp.get(k, {})
            return f"[{card.get('name', k)}] {cp.get('play', 'play it')}"
        if act == "aim":
            return f"{card['name']} (aim at a rival): {card.get('text', '')}"
        if "text" not in card:
            return None
        if act == "shift":
            return f"{card['name']}: {ch}h, +${self.shift_pay(p, card, shift_pay)}. {card.get('text', '')}"
        if act == "study":
            cred = f"{payload['name']} ({payload['track']}), " if payload and payload.get("track") else ""
            _gp16 = _gp()
            _gain16 = (_gp16.study_gain_shown(p, payload) if (_gp16 is not None and hasattr(_gp16, "study_gain_shown") and payload)
                       else (payload or {}).get("cred", 0))
            plus = f", +{_gain16} Credentials" if payload and payload.get("cred") else ""
            return f"{card['name']}: {cred}{ch}h, ${cc} tuition{plus}. {card.get('text', '')}"
        return f"{card['name']}: {card.get('text', '')}"

    # ---------- after any play ----------
    def after_play(self, p, act, card, ctx):
        """Extras the engine branches don't know, for every player. Returns (bonus_hours, cap_to_base)."""
        s = self.S(p)
        typ = card.get("type", act)
        bh, cap = 0, False
        g = _g076()
        if g is not None and act not in ("aim", "clutter"):
            g.after_play(p, act, card, ctx)         # 0.7.6: Experience and role-card extras
        if act in ("aim", "clutter"):
            return 0, False
        c = self.eff(p, card)
        if act == "skip":
            p.shred_clutter(c.get("shred", 0))
            p.bonus_joy = min(25, p.bonus_joy + c.get("joy", 0))
            p.credentials = min(100, p.credentials + c.get("cred", 0))
            cap = True
        if act in ("hustle", "network", "rest", "shift", "study"):
            if act != "rest" and c.get("shred"):
                p.shred_clutter(c["shred"])
            if c.get("joy"):
                p.bonus_joy = max(-25, min(25, p.bonus_joy + c["joy"]))
            if c.get("cred") and not (act == "study" and RL.on() is not None and RL.on().is_on("study_once")):
                p.credentials = min(100, p.credentials + c["cred"])      # a course's own Credentials are already in (Gandor, 0.7.17 r2)
            if act in ("hustle", "rest", "shift", "study") and c.get("clout"):
                p.standing = max(0, min(30, p.standing + c["clout"]))
            if act in ("network", "rest") and c.get("cash"):
                p.cash += c["cash"]
            for _ in range(c.get("burnout_cost", 0)):
                p.add_clutter("burnout")
        if act in ("perk", "signature"):
            for _ in range(c.get("burnout_cost", 0)):
                p.add_clutter("burnout")
        if c.get("clutter"):
            p.add_clutter(c["clutter"])
        # perk / extra keys
        if c.get("draw"):
            self.draw(p, c["draw"])
        # 0.7.16 r2 (Dexter): these two rolls were made in secret, even with "I roll my own dice", and the result
        # was never shown in the window. The player now rolls them (system dice draw the same number as before)
        # and a small window says what came up.
        _gp16 = _gp()
        _cname16 = str(c.get("name") or "Your card")
        # A season saved before r2 has no stored answer for these two rolls: keep its old secret roll, or the
        # replay runs out of step (Dexter, 12-22). boost_per_seat is True only for those seasons.
        _ask16 = _gp16 is not None and hasattr(_gp16, "own_roll") and not (_gp16.PLAY.get("boost_per_seat") and RL.on() is None)
        if c.get("cash_d6"):
            r6 = (_gp16.own_roll(p, self.rng, 6, _cname16, "Roll your d6. " + _d6_words(c["cash_d6"]))
                  if _ask16 else self.rng.randint(1, 6))
            win = c["cash_d6"][r6 - 1]
            p.cash += win
            if self.show(p):
                self.say(f"   {'Nothing this time.' if not win else 'You win $' + format(win, ',') + '!'}")
            if _gp16 is not None and hasattr(_gp16, "tell"):
                _gp16.tell(p, f"{_cname16}: you rolled {r6}", ["Nothing this time." if not win else f"You win ${win:,}."], menu_id="notice_r2")
        if c.get("cash_d20"):
            r = (_gp16.own_roll(p, self.rng, 20, _cname16, f"Roll your d20. A 20 pays ${int(c['cash_d20'].get('20', 0)):,}, 15 to 19 pays ${int(c['cash_d20'].get('15', 0)):,}.")
                 if _ask16 else self.rng.randint(1, 20))
            win = int(c["cash_d20"].get(str(r), 0)) or (int(c["cash_d20"].get("15", 0)) if r >= 15 else 0)
            p.cash += win
            if self.show(p):
                self.say(f"   d20 = {r}. " + ("Nothing." if not win else f"You win ${win:,}!"))
            if _gp16 is not None and hasattr(_gp16, "tell"):
                _gp16.tell(p, f"{_cname16}: you rolled {r}", ["Nothing this time." if not win else f"You win ${win:,}."], menu_id="notice_r2")
            if win >= 1000:
                self.ticker.append(f"{self.nm(p)} won ${win:,} on a lottery ticket. Roz is buying one tomorrow.")
        if c.get("legacy"):
            for _ in range(c["legacy"]):
                p.legacy_tiles.append(("joy", 5))
        if c.get("interview_bonus"):
            s["interview"] += c["interview_bonus"]
        if c.get("interview_auto"):
            s["interview_auto"] = True
        if c.get("no_overtime"):
            cap = True
        if c.get("no_hangry"):
            s["no_hangry"] = self.week
        if c.get("delayed_clutter"):
            s["delayed"].append((self.week + 3, c["delayed_clutter"]))
        if c.get("hand_size_perm"):
            s["hand"] += c["hand_size_perm"]
        if c.get("standard_shift_bonus"):
            s["std_bonus"] += c["standard_shift_bonus"]
        if c.get("passive_weekly") and act != "signature" and act != "perk":
            p.passive_weekly += c["passive_weekly"]
        if c.get("check"):
            stat = c["check"].get("stat", "clout")
            m = p.meters(ctx["data"], ctx["prices"], ctx["deeds_by_id"])
            r = RL.roll(p, self.rng, 20, c.get("name", "Roll"),
                        f"Roll your d20. You add {m.get(stat, 0) // 10} for your {stat.title()}. {c['check']['dc']} or more and it works.")
            tot = r + m.get(stat, 0) // 10
            won = tot >= c["check"]["dc"]
            out = c.get("on_win" if won else "on_fail") or {}
            if out.get("pay_mult_perm"):
                s["pay_mult"] *= out["pay_mult_perm"]
            if out.get("rent_delta"):
                s["rent_delta"] += out["rent_delta"]
            if out.get("clout"):
                RL.over(p, clout=out["clout"])
                p.standing = max(0, min(30, p.standing + out["clout"]))
            if self.show(p):
                self.say(f"   Rolled {r} +{m.get(stat, 0) // 10} = {tot} vs {c['check']['dc']}: " + ("it worked." if won else "it didn't."))
                if _gp() is not None and hasattr(_gp(), "tell"):       # hand play: the roll was only ever in the console
                    _gp().tell(p, f"{c.get('name', 'The roll')}: " + ("it worked" if won else "not this time"),
                               [f"You rolled {r} and added {m.get(stat, 0) // 10} for {str(stat).title()}. You needed {c['check']['dc']}."],
                               menu_id="notice_r2")
        r060 = ctx["data"]["meta"].get("rules_060")
        if c.get("tier_jump") and p.tier < 6 and r060 and self.week < r060["tier_open_week"].get(str(p.tier + 1), 0):
            if self.show(p):
                self.say(f"   They want you, but tier {p.tier + 1} doesn't open until week {r060['tier_open_week'][str(p.tier + 1)]}.")
        elif c.get("tier_jump") and p.tier < 6:
            nt = ctx["data"]["tiers"][p.tier]
            m = p.meters(ctx["data"], ctx["prices"], ctx["deeds_by_id"])
            if m["clout"] >= nt.get("clout_floor", 0) and p.credentials >= nt.get("cred_floor", 0):
                old_tier = p.tier
                p.tier += 1
                if self.show(p):
                    self.say(f"   You skip the line: {p.path['titles'][p.tier - 1]}.")
                    if _gp() is not None and hasattr(_gp(), "tell"):
                        _gp().tell_promotion(p, old_tier, skipped=True)
                self.ticker.append(f"{self.nm(p)} got poached up a rung.")
                gp = _gp()
                if gp and hasattr(gp, "record_event"):
                    gp.record_event(p, {
                        "type": "promo", "from_tier": old_tier, "tier": p.tier, "job": p.role_title,
                        "caption": f"{gp._short_seat_name(p)} promoted to Tier {p.tier}: {p.role_title}.",
                    })
            elif self.show(p):
                self.say("   They liked you. Not enough yet: you don't meet the next tier's floor.")
                if _gp() is not None and hasattr(_gp(), "tell"):
                    _gp().tell(p, "Not enough yet", [f"They liked you, but Tier {p.tier + 1} needs {nt.get('clout_floor', 0)} Clout and "
                                                     f"{nt.get('cred_floor', 0)} Credentials."], menu_id="notice_r2")
        if c.get("rival_clout"):
            t = self._pick_target(p, "Who loses the Clout?", aimed=False)
            if t:
                if not (c["rival_clout"] < 0 and SK.of(t) is not None and SK.of(t).clout_safe(t, c["rival_clout"])):
                    t.standing = max(0, t.standing + c["rival_clout"])
        if c.get("change_path"):
            self._change_path(p, ctx)
        if c.get("retire"):
            self._retire(p, c["retire"])
        if c.get("peek_rival") and self.show(p):
            t = self._pick_target(p, "Whose hand do you peek at?", aimed=False)
            if t:
                self.say(f"   {t.name.split()[0]} holds: " + ", ".join(x.get("name", x.get("id", "?")) for x in t.hand))
        if c.get("peek_market"):
            self.peek_pending = True
        if c.get("replay"):
            bh += self._replay(p, ctx)
        if c.get("skip_week"):
            if self.show(p):
                self.say("   You take the whole week. The city carries on without you, which is the point.")
            self.log.append((self.week, f"You took a whole week off ({card['name']})."))
        if c.get("retire_self"):
            for _pl in (p.hand, p.discard, p.deck):
                if card in _pl:
                    _pl.remove(card)
                    break
        self._apply_gem821_hooks(p, card, ctx)
        s["played"] += [act, typ]
        card["_played_week"] = self.week
        return bh, cap

    def draw(self, p, n):
        for _ in range(n):
            if not p.deck:
                if not p.discard:
                    return
                p.deck, p.discard = p.discard, []
                self.rng.shuffle(p.deck)
            p.hand.append(p.deck.pop())

    def _retire(self, p, n):
        for _i17 in range(n):
            if self._deck_size(p) <= 12:
                return
            cards = [c for c in p.deck + p.discard if c.get("type") != "clutter"]
            if not cards:
                return
            if self.show(p):
                for i, c in enumerate(cards, 1):
                    self.say(f"   {i}. {c.get('name', c.get('id'))}")
                opts = [{
                    "key": str(i), "label": c.get("name", c.get("id", "")), "cost": "",
                    "effect": "Retire from deck", "button_label": f"Retire {c.get('name', c.get('id', ''))}",
                    "disabled": False, "disabled_reason": None,
                } for i, c in enumerate(cards, 1)]
                opts.append({"key": "", "label": "Stop Retiring", "cost": "", "effect": "", "button_label": "Done", "disabled": False, "disabled_reason": None})
                _set_menu({
                    "id": "deck_retire",
                    "title": "Retire a Card",
                    "subtitle": "Remove a card from your deck permanently.",
                    "input_mode": "buttons",
                    "options": opts,
                    "left": n - _i17,
                })
                try:
                    a = self.ask(" Retire which card for good (Enter to stop)? ").strip()
                finally:
                    _set_menu(None)
                if not a.isdigit() or not 1 <= int(a) <= len(cards):
                    return
                pick = cards[int(a) - 1]
            else:
                pick = min(cards, key=lambda c: (c.get("id") not in RETIRABLE, self.val(c)))
            for pile in (p.discard, p.deck):
                if pick in pile:
                    pile.remove(pick)
                    break
            if self.show(p):
                self.say(f"   {pick.get('name')} is gone from your deck.")

    @staticmethod
    def _replay_cred(c):
        return max(0, c.get("cred", 0) or (int(c.get("_study17") or 0) if RL.on() is not None else 0))

    def _copied_shift(self, p, c):
        """What a copied shift pays: half, rounded down (Gandor, 0.8.1). A copy costs no hours. Older seasons keep the whole sum."""
        pay = self.shift_pay(p, c, p.path["shift_pay"][p.tier - 1])
        return int(pay) // 2 if RL.on() is not None and RL.on().is_on("copied_shift_half") else pay

    def _replay_words(self, p, c):
        """0.7.17: what copying this card would give, on its button."""
        if RL.on() is None:
            return ""
        e = self.eff(p, c)
        cash = self._copied_shift(p, e) if e.get("type") == "shift" else max(0, e.get("cash", 0))
        bits = [f"+${int(cash):,}"] if cash else []
        bits += [f"+{int(v)} {n}" for v, n in ((max(0, e.get("clout", 0)), "Clout"), (max(0, e.get("joy", 0)), "Joy"), (self._replay_cred(dict(e, _study17=c.get("_study17"))), "Credentials"),
                                               (e.get("bonus_hours", 0), "hours")) if v]
        return ": " + (", ".join(bits) or "nothing to copy")

    def _replay(self, p, ctx):
        played = [c for c in p.discard + p.hand if c.get("_played_week") == self.week and not c.get("replay")]
        if not played:
            if self.show(p):
                self.say("   Nothing to replay yet this week.")
            return 0
        if self.show(p):
            for i, c in enumerate(played, 1):
                self.say(f"   {i}. {c.get('name')}")
            _set_menu({
                "id": "deck_replay",
                "title": "Copy a Card",
                "subtitle": "Pick a card you played this week. You get what it gave once more." + (
                    " A shift pays half its money the second time." if RL.on() is not None and RL.on().is_on("copied_shift_half") and any(self.eff(p, c).get("type") == "shift" for c in played) else ""),
                "input_mode": "buttons",
                "options": [{
                    "key": str(i), "label": c.get("name", ""), "cost": "",
                    "effect": c.get("text", "Replay gains"), "button_label": f"Copy {c.get('name', '')}" + self._replay_words(p, c),
                    "disabled": self._replay_words(p, c).endswith("nothing to copy") and any(
                        not self._replay_words(p, x).endswith("nothing to copy") for x in played), "disabled_reason": None,
                } for i, c in enumerate(played, 1)],
            })
            try:
                a = self.ask(" Replay which card's gains? ").strip()
            finally:
                _set_menu(None)
            c = played[int(a) - 1] if a.isdigit() and 1 <= int(a) <= len(played) else played[0]
        else:
            c = max(played, key=self.val)
        c = self.eff(p, c)
        if c.get("type") == "shift":
            p.cash += self._copied_shift(p, c)
        p.cash += max(0, c.get("cash", 0)) if c.get("type") != "shift" else 0
        RL.over(p, clout=max(0, c.get("clout", 0)))
        p.standing = min(30, p.standing + max(0, c.get("clout", 0)))
        RL.over(p, joy=max(0, c.get("joy", 0)))
        p.bonus_joy = min(25, p.bonus_joy + max(0, c.get("joy", 0)))
        _w17 = self._replay_words(p, c)
        p.credentials = min(100, p.credentials + self._replay_cred(c))
        if self.show(p):
            self.say(f"   The favor pays out: {c.get('name')} again{_w17}.")
        return c.get("bonus_hours", 0)

    def _change_path(self, p, ctx):
        paths = [k for k in ctx["data"]["paths"] if k != p.path_id]
        if self.show(p):
            for i, k in enumerate(paths, 1):
                self.say(f"   {i}. {ctx['data']['paths'][k]['name']}")
            opts = [{
                "key": str(i), "label": ctx["data"]["paths"][k]["name"], "cost": "",
                "effect": f"Switch to {ctx['data']['paths'][k]['titles'][p.tier - 1]}",
                "button_label": f"{ctx['data']['paths'][k]['name']} · {ctx['data']['paths'][k]['titles'][p.tier - 1]}",
                "disabled": False, "disabled_reason": None,
            } for i, k in enumerate(paths, 1)]
            opts.append({"key": "", "label": "Keep Current Path", "cost": "", "effect": p.path["name"], "button_label": f"Keep {p.path['name']}", "disabled": False, "disabled_reason": None})
            _set_menu({
                "id": "deck_change_path",
                "title": "Career Lateral Offer",
                "subtitle": "Switch career path at your current tier, or stay.",
                "input_mode": "buttons",
                "options": opts,
            })
            try:
                a = self.ask(" Which path does the letter offer? (Enter keeps yours) ").strip()
            finally:
                _set_menu(None)
            if not a.isdigit() or not 1 <= int(a) <= len(paths):
                return
            new = paths[int(a) - 1]
        else:
            new = self.rng.choice(paths)
        old = p.path["name"]
        p.path_id, p.path = new, ctx["data"]["paths"][new]
        self.log.append((self.week, f"You left {old} for {p.path['name']}, same tier."))
        if self.show(p):
            self.say(f"   You're {p.path['titles'][p.tier - 1]} now. Everyone at the old job acts weird.")

    def mark_played(self, card):
        card["_played_week"] = self.week

    # ---------- rival cards ----------
    def _score(self, q):
        return q.cash / 100.0 + q.standing * 2 + q.credentials / 5.0

    def _alive_others(self, p):
        return [q for q in self.players if q is not p and not q.burnout_lost]

    def _pick_target(self, p, prompt, aimed=True, free_leader=None, note16=""):
        overall = self._alive_others(p)
        if not overall:
            return None
        overall_lead = max(overall, key=self._score) if aimed else None
        s = self.S(p)
        others = ([q for q in overall if q is not s["last_target"]] or overall) if aimed else list(overall)
        if free_leader is not None:
            others = [q for q in others if q is free_leader] or others
        if not others:
            return None
        if not self.show(p):
            g = _g076()
            gp = _gp()
            if not self.human(p) and gp and hasattr(gp, "finishing") and gp.finishing():
                others = [q for q in others if not self.human(q)]
                if not others:
                    return None
            if g is not None:
                return max(others, key=lambda q: self._score(q) * g.target_weight(p, q))   # 0.7.6: grudges
            return max(others, key=self._score)
        for i, q in enumerate(others, 1):
            note = "  (the leader: aiming at them costs no hours)" if q is overall_lead and aimed else ""
            self.say(f"   {i}. {q.name}" + note)
        _set_menu({
            "id": "deck_target",
            "title": prompt,
            "subtitle": (note16 + "  Pick a rival.") if note16 else "Pick a rival.",
            "input_mode": "buttons",
            "options": [{
                "key": str(i),
                "label": q.name,
                "cost": "Free" if (q is overall_lead and aimed) else "",
                "effect": f"Tier {q.tier}" + (" · Leader (free)" if (q is overall_lead and aimed) else ""),
                "button_label": f"{q.name} · Tier {q.tier}" + (" · in the lead (0h)" if (q is overall_lead and aimed) else ""),
                "disabled": False,
                "disabled_reason": None,
            } for i, q in enumerate(others, 1)],
        })
        try:
            a = self.ask(f" {prompt} ").strip()
        finally:
            _set_menu(None)
        return others[int(a) - 1] if a.isdigit() and 1 <= int(a) <= len(others) else others[0]

    def play_aim(self, p, card, ctx):
        """The human plays an aimed card. Returns the hours to refund (aiming at the leader is free)."""
        ch = card.get("hours", 0)
        s = self.S(p)
        paid = s.get("_aim_paid", {}).pop(id(card), ch)
        overall = self._alive_others(p)
        overall_lead = max(overall, key=self._score) if overall else None
        free_leader = overall_lead if (paid < ch and overall_lead is not None) else None
        t = self._pick_target(p, "Aim at whom?", aimed=True, free_leader=free_leader,
                              note16=_aim_words16(card))
        if not t:
            return paid
        if card in p.hand:
            p.hand.remove(card)
            p.discard.append(card)
        refund = paid if t is overall_lead else 0
        self._aim(p, t, card)
        return refund

    def bot_aims(self, p):
        """Gandor's bot rule: an AI rival plays its first aimed card when it draws one (0 hours)."""
        if self.human(p) or self.S(p)["aimed_week"] == self.week:
            return
        aimed = [c for c in p.hand if c.get("type") == "rival" and c.get("aim") != "counter"]
        if not aimed:
            return
        others = self._alive_others(p)
        last = self.S(p)["last_target"]
        others = [q for q in others if q is not last] or others
        if not others:
            return
        c = aimed[0]
        p.hand.remove(c)
        p.discard.append(c)
        g = _g076()
        if g is not None:
            target = max(others, key=lambda q: self._score(q) * g.target_weight(p, q))   # 0.7.6: grudges
        else:
            target = max(others, key=self._score)
        gp = _gp()
        if self.human(target) and gp and hasattr(gp, "finishing") and gp.finishing():
            gp.R17.get("finish").spare(p)            # 0.7.18: the season is won, and nobody aims at you any more
            return
        if gp and hasattr(gp, "record_event"):
            who = gp._short_seat_name(p)
            whom = gp._short_seat_name(target)
            gp.record_event(p, {
                "type": "card", "card_id": c.get("id", ""), "name": c.get("name", ""), "act": "aim",
                "cost_hours": 0, "cost_cash": 0, "cost": "0h", "effect_text": f"aimed at {whom}",
                "target": target.name, "caption": f"{who} played {c['name']} on {whom}.",
            })
        self._aim(p, target, c)

    def _counter_of(self, t):
        for c in t.hand:
            if c.get("type") == "rival" and c.get("aim") == "counter":
                return c
        return None

    def _react(self, t, src, card, depth):
        """Does t answer the card aimed at it? Returns the counter card or None."""
        if not self.show(t):
            if (card.get("pay") or {}).get("to_target", 0) > 0:
                return None                         # GRL-09 react fix: a bot never cancels a gift aimed at it
            return self._counter_of(t)
        counters = [c for c in t.hand if c.get("type") == "rival" and c.get("aim") == "counter"]
        if not counters:
            return None
        self.say("")
        self.say(f" INCOMING  {src.name} aims {card['name']} at you: {card.get('text', '')}")
        for i, c in enumerate(counters, 1):
            self.say(f"   {i}. {c['name']}: {c.get('text', '')}")
        opts = [{
            "key": str(i), "label": c["name"], "cost": "0h", "effect": c.get("text", ""),
            "button_label": f"{c['name']} · 0h · {c.get('text', '')}", "disabled": False, "disabled_reason": None,
            "card_id": c.get("id", ""),
        } for i, c in enumerate(counters, 1)]
        opts.append({"key": "", "label": "Take the Hit", "cost": "", "effect": "No counter", "button_label": "Take the Hit", "disabled": False, "disabled_reason": None})
        _set_menu({
            "id": "deck_react",
            "title": f"Incoming: {card['name']}",
            "subtitle": f"{src.name} aimed {card['name']} at you: {card.get('text', '')}",
            "input_mode": "buttons",
            "options": opts,
        })
        try:
            a = self.ask(" Play a reaction (number), or Enter to take it? ").strip()
        finally:
            _set_menu(None)
        if a.isdigit() and 1 <= int(a) <= len(counters):
            return counters[int(a) - 1]
        return None

    def _aim(self, src, t, card, depth=0):
        s = self.S(src)
        s["aimed_week"] = self.week
        s["last_target"] = t
        who, whom = self.nm(src), ("you" if self.human(t) else t.name.split()[0])
        ts = self.S(t)
        if ts["ooo"] == self.week:
            self.ticker.append(f"{who} aimed {card['name']} at {whom}. The auto-reply was smug.")
            return
        if src in ts["shield_from"]:
            ts["shield_from"].discard(src)
            self.ticker.append(f"{who} aimed {card['name']} at {whom}, but the intern owed {whom} a favor. It fizzled.")
            return
        k = self._react(t, src, card, depth) if depth < 2 else None
        if k:
            if k in t.hand:
                t.hand.remove(k)
                t.discard.append(k)
            gp = _gp()
            if gp and hasattr(gp, "record_event"):
                gp.record_event(t, {
                    "type": "card", "card_id": k.get("id", ""), "name": k.get("name", ""), "act": "counter",
                    "cost_hours": 0, "cost_cash": 0, "cost": "0h", "effect_text": f"countered {who}",
                    "target": src.name, "caption": f"{gp._short_seat_name(t)} played {k['name']} ({who}).",
                })
            kind = k.get("counter")
            if k.get("role_counter"):                     # 0.7.6 role Reaction card: block it and gain Clout
                t.standing = max(0, min(30, t.standing + int((k.get("role_effect") or {}).get("clout", 0))))
            tn = "You" if self.human(t) else t.name.split()[0]
            vk = {"cancel": "i_not_today", "immune": "i_ooo", "cancel_punish": "i_hr", "reverse": "i_bounce"}.get(kind)
            said = fix_you(self.vl("aimed", vk, **{"from": who, "to": tn})) if vk else ""
            if said:
                self.ticker.append(f"{who} aimed {card['name']} at {whom}. " + said)
                if kind == "immune":
                    ts["ooo"] = self.week
                    return
                if kind == "cancel":
                    return
                if kind == "cancel_punish":
                    src.standing = max(0, src.standing + (0 if SK.of(src) is not None and SK.of(src).clout_safe(src, 4) else k.get("punish", {}).get("clout", -4)))
                    return
            if kind == "cancel":
                self.ticker.append(f"{who} aimed {card['name']} at {whom}. {self.nm(t)} said Not Today.")
                return
            if kind == "immune":
                ts["ooo"] = self.week
                self.ticker.append(f"{who} aimed {card['name']} at {whom}. Out of Office. The auto-reply was smug.")
                return
            if kind == "cancel_punish":
                src.standing = max(0, src.standing + (0 if SK.of(src) is not None and SK.of(src).clout_safe(src, 4) else k.get("punish", {}).get("clout", -4)))
                self.ticker.append(f"{who} aimed {card['name']} at {whom}, and HR was CC'd. {who} lost Clout.")
                return
            if kind == "reverse":
                if not said:
                    self.ticker.append(f"{who} aimed {card['name']} at {whom}. Reply-All Back: it bounced.")
                if depth < 1:
                    # the original sender may bounce it once more
                    k2 = self._react(src, t, card, depth + 1)
                    if k2 and k2.get("counter") == "reverse":
                        if k2 in src.hand:
                            src.hand.remove(k2)
                            src.discard.append(k2)
                        if gp and hasattr(gp, "record_event"):
                            gp.record_event(src, {
                                "type": "card", "card_id": k2.get("id", ""), "name": k2.get("name", ""), "act": "counter",
                                "cost_hours": 0, "cost_cash": 0, "cost": "0h", "effect_text": f"re-bounced {tn}",
                                "target": t.name, "caption": f"{gp._short_seat_name(src)} played {k2['name']}.",
                            })
                        self.ticker.append("And bounced back again. Reply-All Back on a Reply-All Back. Crosstown applauds.")
                        self._resolve(src, t, card)
                        return
                self._resolve(t, src, card)
                return
        self._resolve(src, t, card)

    def _resolve(self, src, t, card):
        g = _g076()
        if g is not None and card.get("aim") in ("steal", "sabotage"):
            g.on_hit(src, t, card.get("name", "that card"))   # 0.7.6: the target takes a grudge (Clock GEM-185)
        who, whom = self.nm(src), ("you" if self.human(t) else t.name.split()[0])
        st, pay, sab = card.get("steal", {}), card.get("pay", {}), card.get("sabotage", {})
        others = self._alive_others(src)
        ts = self.S(t)
        if card.get("risk_d6"):
            if RL.roll(src, self.rng, 6, card.get("name", "Roll"), "Roll your d6. On a 1 or 2 you are caught: you lose 4 Clout and "
                       f"{'you' if self.human(t) else t.name.split()[0]} gain{'' if self.human(t) else 's'} 4.") <= 2:
                src.standing = max(0, src.standing - 4)
                RL.over(t, clout=4)
                t.standing = min(30, t.standing + 4)
                to = "You" if self.human(t) else t.name.split()[0]
                self.ticker.append(fix_you(self.vl("aimed", "i_con_caught", **{"from": who, "to": to})) or f"{who} tried to sell {whom} a 'sure thing'. {whom.capitalize()} saw through it.")
                return
        if st.get("clout") and not (SK.of(t) is not None and SK.of(t).clout_safe(t, st["clout"])):
            n = min(t.standing, st["clout"])
            t.standing -= n
            RL.over(src, clout=n)
            src.standing = min(30, src.standing + n)
        if st.get("cash"):
            n = max(0, min(t.cash, st["cash"]))
            t.cash -= n
            src.cash += n
        if st.get("joy"):
            t.bonus_joy = max(-25, t.bonus_joy - st["joy"])
            RL.over(src, joy=st["joy"])
            src.bonus_joy = min(25, src.bonus_joy + st["joy"])
        if st.get("passive"):
            n = min(t.passive_weekly, st["passive"]) * st.get("passive_weeks", 3)
            t.cash -= n
            src.cash += n
        if st.get("card_swap") and t.hand and src.hand:
            # 0.7.17: a keepsake never changes hands (without keepsakes these are the same dice as before)
            ma = [i for i, c in enumerate(src.hand) if c.get("kind") != "keepsake"] or [0]
            mb = [i for i, c in enumerate(t.hand) if c.get("kind") != "keepsake"] or [0]
            a, b = ma[self.rng.randrange(len(ma))], mb[self.rng.randrange(len(mb))]
            if src.hand[a].get("kind") != "keepsake" and t.hand[b].get("kind") != "keepsake":
                src.hand[a], t.hand[b] = t.hand[b], src.hand[a]
        if pay.get("both"):
            src.cash -= pay["both"]
            t.cash -= pay["both"]
            g = card.get("gain", {}).get("clout", 3)
            RL.over(src, clout=g)
            src.standing = min(30, src.standing + g)
            RL.over(t, clout=g)
            t.standing = min(30, t.standing + g)
        if pay.get("to_target"):
            src.cash -= pay["to_target"]
            t.cash += pay["to_target"]
        if pay.get("from_all"):
            for q in others:
                q.cash -= pay["from_all"]
                src.cash += pay["from_all"]
                # hand play: a rival passed the hat at somebody else and $35 left your purse with no word about it
                if self.human(q) and q is not t and not self.human(src) and _gp() is not None and hasattr(_gp(), "tell"):
                    _gp().tell(q, card["name"], [f"{who} is collecting from everyone. You pay ${pay['from_all']}."], menu_id="notice_r2")
        if card.get("toll_double"):
            self.S(src)["toll"] = self.week
        if card.get("shield_from_target"):
            self.S(src)["shield_from"].add(t)
        if card.get("draw"):
            self.draw(src, card["draw"])
        if sab.get("clutter"):
            for _ in range(sab.get("n", 1)):
                t.add_clutter(sab["clutter"])
        lost = ""
        if sab.get("discard") and t.hand:
            gone = t.hand.pop(self.rng.randrange(len(t.hand)))
            t.discard.append(gone)
            lost = gone.get("name", "")
        if sab.get("all_clout"):
            for q in others:
                if sab["all_clout"] < 0 and SK.of(q) is not None and SK.of(q).clout_safe(q, sab["all_clout"]):
                    continue
                q.standing = max(0, q.standing + sab["all_clout"])
            for k, v in (card.get("self") or {}).items():
                if k == "joy":
                    src.bonus_joy = max(-25, src.bonus_joy + v)
        if sab.get("hours_next_week"):
            ts["hours_next"] += sab["hours_next_week"]
        if sab.get("interview"):
            ts["interview"] += sab["interview"]
        to = "You" if self.human(t) else t.name.split()[0]
        line = self.vl("aimed", card.get("id", ""), **{"from": who, "to": to})
        line = fix_you(line) if line else f"{who} played {card['name']} on {whom}."
        if st.get("clout"):
            line += f" ({to} -{st['clout']} Clout.)"
        elif st.get("cash"):
            line += f" ({to} -${st['cash']}.)"
        elif sab.get("clutter"):
            line += f" ({to}: +1 {sab['clutter'].replace('_', ' ').title()}.)"
        if lost:
            line += f" {to} lost: {lost}."
        if sab.get("hours_next_week"):
            line += f" ({to}: {sab['hours_next_week']} hours next week.)"
        self.ticker.append(line)

    # ---------- movement and Vance ----------
    def _dist(self, a, b):
        return _GB.BOARD.dist(a, b)

    def move(self, p, newpos, spin, ctx):
        """Before the engine resolves the space: movement cards. Returns the position to resolve."""
        mv = [c for c in p.hand if c.get("type") == "move"]
        if not mv:
            return newpos
        board = ctx["data"]["board_spaces"]
        if self.show(p):
            self.say("")
            self.say(f" MOVE  You spun {spin}: {board[newpos]['name']}.  {self.sname} is at {board[self.vance]['name']}.")
            for i, c in enumerate(mv, 1):
                self.say(f"   {i}. {c['name']}: {c.get('text', '')}")
            opts = [{
                "key": str(i), "label": c["name"], "cost": f"{c.get('hours', 0)}h" if c.get("hours") else "0h",
                "effect": c.get("text", ""), "button_label": f"{c['name']} · {c.get('text', '')}",
                "disabled": False, "disabled_reason": None, "card_id": c.get("id", ""),
            } for i, c in enumerate(mv, 1)]
            opts.append({
                "key": "", "label": "Take the Spin", "cost": "", "effect": board[newpos]["name"],
                "button_label": f"Keep Spin ({spin}) · {board[newpos]['name']}", "disabled": False, "disabled_reason": None,
            })
            _set_menu({
                "id": "deck_move",
                "title": f"Commute Roll: {spin}",
                "subtitle": f"You rolled {spin} to {board[newpos]['name']}. Play a movement card or keep your spin.",
                "input_mode": "buttons",
                "options": opts,
            })
            try:
                a = self.ask(" Play a movement card (number), or Enter to take the spin? ").strip()
            finally:
                _set_menu(None)
            if not (a.isdigit() and 1 <= int(a) <= len(mv)):
                return newpos
            c = mv[int(a) - 1]
        else:
            c = mv[0]
            bad = board[newpos].get("kind") == "sticky_trap"
            m = c.get("move", {})
            if not (m.get("to") or m.get("rival_back") or m.get("swap_with_rival") or m.get("plant_trap") or (bad and (m.get("stay") or m.get("choose")))):
                return newpos
        m = c.get("move", {})
        pos = newpos
        gp = _gp()
        if m.get("to") == "next_payday":
            pos = min(PAYDAYS, key=lambda x: _GB.BOARD.ahead(p.pos, x))
        elif m.get("to") == "salesman":
            pos = self.vance
        elif m.get("to") == "any":
            pos = self._choose_space(p, list(_GB.BOARD.ids), board, default=(PAYDAYS[0] if p.cash < 800 else self.vance))
        elif m.get("to") == "any_in_district":
            dist = board[p.pos]["district"]
            opts = [b["idx"] for b in board if b["district"] == dist and b["kind"] != "sticky_trap"]
            pos = self._choose_space(p, opts, board, default=next((x for x in opts if board[x]["kind"] == "payday"), opts[0]))
        elif m.get("stay"):
            pos = p.pos
            self.S(p)["stay_in"] = self.week
        elif m.get("choose"):
            opts = [_GB.BOARD.step(p.pos, k) for k in m["choose"]]
            pos = self._choose_space(p, opts, board, default=next((x for x in opts if board[x]["kind"] != "sticky_trap"), opts[0]))
        elif m.get("shortcut_reach"):
            for k in range(0, m["shortcut_reach"] + 1):
                q = _GB.BOARD.step(newpos, k)
                if board[q].get("shortcut_to") is not None:
                    pos = board[q]["shortcut_to"]
                    break
        elif m.get("rival_back") or m.get("swap_with_rival") or m.get("plant_trap"):
            t = self._pick_target(p, "Aim the move at whom?", aimed=False)
            if t:
                ts = self.S(t)
                who, whom = self.nm(p), ("you" if self.human(t) else t.name.split()[0])
                if ts["ooo"] == self.week:
                    self.ticker.append(f"{who} tried {c['name']} on {whom}. Out of Office.")
                elif m.get("rival_back"):
                    t_old = t.pos
                    t.pos = _GB.BOARD.step(t.pos, -m["rival_back"])
                    self.ticker.append(f"{who} told {whom} it was 'the next stop'. It wasn't.")
                    if gp and hasattr(gp, "record_event"):
                        gp.record_event(t, {
                            "type": "move", "kind": "pushed", "card_id": c.get("id", ""),
                            "from_sq": t_old, "to_sq": t.pos, "path": [t.pos], "space": board[t.pos]["name"],
                            "caption": f"{gp._short_seat_name(t)} moved back to {board[t.pos]['name']}.",
                        })
                    self.resolve_moved(t, ctx)
                elif m.get("swap_with_rival"):
                    t_old = t.pos
                    t.pos, pos = newpos, t_old
                    sat = "you were" if who == "You" else f"{who} was"
                    self.ticker.append(f"{who} swapped desks with {whom}. They came back from lunch and {sat} in their chair.")
                    if gp and hasattr(gp, "record_event"):
                        gp.record_event(t, {
                            "type": "move", "kind": "swap", "card_id": c.get("id", ""),
                            "from_sq": t_old, "to_sq": t.pos, "path": [t.pos], "space": board[t.pos]["name"],
                            "caption": f"{gp._short_seat_name(t)} swapped to {board[t.pos]['name']}.",
                        })
                    self.resolve_moved(t, ctx)
                elif m.get("plant_trap"):
                    t.add_clutter("chores")
                    self.ticker.append(f"{who} reported a pothole on {'your' if whom == 'you' else whom + chr(39) + 's'} route. Civic duty.")
                if ts["ooo"] != self.week and _g076() is not None:
                    _g076().on_hit(p, t, c.get("name", "that card"), kind="move")   # 0.7.6: grudges
        if c in p.hand:
            p.hand.remove(c)
            p.discard.append(c)
        p.cash += c.get("cash", 0)
        if c.get("joy"):
            RL.over(p, joy=c["joy"])
            p.bonus_joy = min(25, p.bonus_joy + c["joy"])
        if c.get("shred"):
            p.shred_clutter(c["shred"])
        self.S(p)["move_hours"] = c.get("hours", 0)
        if gp and hasattr(gp, "record_event"):
            who_s = gp._short_seat_name(p)
            mv_h = c.get("hours", 0)
            gp.record_event(p, {
                "type": "card", "card_id": c.get("id", ""), "name": c.get("name", ""), "act": "move",
                "cost_hours": mv_h, "cost_cash": 0, "cost": f"{mv_h}h" if mv_h else "0h",
                "effect_text": f"moved to {board[pos]['name']}", "target": None,
                "caption": f"{who_s} played {c['name']} ({board[pos]['name']}).",
            })
            if pos != newpos or m.get("stay"):
                gp.record_event(p, {
                    "type": "move", "kind": "card", "card_id": c.get("id", ""), "card_name": c.get("name", ""),
                    "from_sq": newpos, "to_sq": pos, "path": [pos], "space": board[pos]["name"],
                    "caption": f"{who_s} hopped via {c['name']} to {board[pos]['name']}.",
                })
        if self.show(p):
            if m.get("rival_back") or m.get("plant_trap"):
                self.say(f"   {c['name']} is played. You keep your spin: {board[pos]['name']}.")
            elif m.get("swap_with_rival"):
                self.say(f"   {c['name']}: you take their spot, {board[pos]['name']}.")
            else:
                self.say(f"   {c['name']}: you go to {board[pos]['name']}.")
        return pos

    def stayed(self, p):
        return self.S(p).get("stay_in") == self.week

    def resolve_moved(self, t, ctx):
        """Gandor 12-17: a rival you move resolves the space they land on. Same effects as the board; hours they
        lose come off their next week (their hours this week may already be spent). No shortcut chaining."""
        sp = ctx["data"]["board_spaces"][t.pos]
        k = sp["kind"]
        nm = "You" if self.human(t) else t.name.split()[0]
        got = ""
        if k == "payday":
            t.cash += 80 * t.tier
            got = f"payday, +${80 * t.tier}"
        elif k == "audit":
            t.cash += 110 * (1 + t.kids)
            got = f"the audit refund, +${110 * (1 + t.kids)}"
        elif k == "family":
            if t.cash >= 75:
                t.cash -= 75
                RL.over(t, joy=5)
                t.bonus_joy = min(25, t.bonus_joy + 5)
                t.legacy_tiles.append(("joy", self.rng.randint(4, 10)))
                self.S(t)["hours_next"] -= 4
                got = "a family evening (-$75, Joy +5, 4 hours next week)"
        elif k == "sticky_trap":
            if sp.get("trap_id") == "dmv":
                if t.meters(ctx["data"], ctx["prices"], ctx["deeds_by_id"])["clout"] < 50:
                    self.S(t)["hours_next"] -= 6
                    got = "the DMV line (6 hours next week)"
            elif sp.get("trap_id") == "gridlock":
                if t.cash >= 300:
                    t.cash -= 40
                    got = "gridlock (-$40)"
                else:
                    self.S(t)["hours_next"] -= 6
                    got = "gridlock (6 hours next week)"
        if sp.get("deed") and ctx.get("deed_owners") is not None:
            owner = ctx["deed_owners"].get(sp["deed"])
            if owner is not None and owner is not t and not owner.deeds[sp["deed"]]["mortgaged"]:
                fee = 25.0 * self.toll(owner)
                t.cash -= fee
                owner.cash += fee
                got = (got + ", " if got else "") + f"rent to {'you' if self.human(owner) else owner.name.split()[0]} (${fee:,.0f})"
        line = f"{nm} landed on {sp['name']}" + (f": {got}." if got else ".")
        self.ticker.append(line)
        if self.show(t):
            self.say(f" MOVED  {line}")

    def _choose_space(self, p, opts, board, default):
        if not self.show(p):
            return default
        for i, x in enumerate(opts, 1):
            self.say(f"   {i}. {board[x]['name']}" + (f"  ({self.sname.split()[0]} is here)" if x == self.vance else ""))
        _set_menu({
            "id": "deck_space",
            "title": "Choose Destination",
            "subtitle": "Pick which square to move to.",
            "input_mode": "buttons",
            "options": [{
                "key": str(i),
                "label": board[x]["name"],
                "cost": "",
                "effect": board[x].get("district", "") + (f" · {self.sname.split()[0]} is here" if x == self.vance else ""),
                "button_label": board[x]["name"] + (" (Barnaby)" if x == self.vance else ""),
                "disabled": False,
                "disabled_reason": None,
                "space_idx": x,
            } for i, x in enumerate(opts, 1)],
        })
        try:
            a = self.ask(" Go where? ").strip()
        finally:
            _set_menu(None)
        return opts[int(a) - 1] if a.isdigit() and 1 <= int(a) <= len(opts) else default

    def move_hours(self, p):
        s = self.S(p)
        h, s["move_hours"] = s.get("move_hours", 0), 0
        return h

    def vance_visit(self, p, ctx):
        s = self.S(p)
        if s["dealt"] == self.week or self._dist(p.pos, self.vance) > 1:
            return
        s["dealt"] = self.week
        act = self.act(self.week)
        gp = _gp()
        if not self.show(p):
            if p.cash > 1500 + 300 * act:
                rp = self._pool_for_act("rare", act)
                opts = self.rng.sample(rp, min(2, len(rp)))
                cost = 300 * act
                p.cash -= cost
                chosen = copy.deepcopy(max(opts, key=self.val))
                p.add_card_to_deck(chosen)
                if gp and hasattr(gp, "record_event"):
                    gp.record_event(p, {
                        "type": "buy", "category": "barnaby", "item_id": chosen.get("id", ""),
                        "item": chosen.get("name", ""), "price": cost,
                        "caption": f"{gp._short_seat_name(p)} bought {chosen.get('name')} (-${cost:,}).",
                    })
            elif p.cash > 500:
                p.cash -= 120
                r = self.rng.randint(1, 6)
                if r <= 3:
                    p.add_clutter("knockoff")
                    self._rumor(f"{self.nm(p)} bought a 'rare' from {self.sname}. It ticks. Loudly.")
                    if gp and hasattr(gp, "record_event"):
                        gp.record_event(p, {
                            "type": "buy", "category": "barnaby", "item_id": "knockoff",
                            "item": "Sealed Card (Knockoff)", "price": 120,
                            "caption": f"{gp._short_seat_name(p)} bought a sealed card (-$120).",
                        })
                else:
                    chosen = copy.deepcopy(self.rng.choice(self._pool_for_act("rare" if r == 6 else "uncommon", act)))
                    p.add_card_to_deck(chosen)
                    if gp and hasattr(gp, "record_event"):
                        gp.record_event(p, {
                            "type": "buy", "category": "barnaby", "item_id": chosen.get("id", ""),
                            "item": chosen.get("name", ""), "price": 120,
                            "caption": f"{gp._short_seat_name(p)} bought {chosen.get('name')} (-$120).",
                        })
            return
        V = self.D["salesman"]
        self.say("")
        self.say(f" {self.sname.upper()}, PURVEYOR  {V.get('look', '')}")
        g = self.vl("salesman", "greeting")
        if g:
            self.say(f"   {g}")
        bye = lambda: self.say("   " + (self.vl("salesman", "farewell") or "He tips his hat."))
        price = 300 * act
        pair = None                                     # 0.7.17: he shows the same two rares for the whole visit
        try:
            while True:
                self.say(f" Cash {money(p.cash)}. One deal a week:")
                self.say(f"   1. The Genuine Article: see two rares, buy one for ${price:,}.")
                self.say("   2. Too Good to Be True: $120 for a sealed card. He swears it's a rare.")
                self.say("   3. Trade-In: give him a card from your hand for a random uncommon.")
                self.say("   4. He Buys: sell him a card from your hand ($40 common, $80 uncommon, $160 rare); it leaves your deck.")
                if not s["tip_used"]:
                    self.say("   5. A Tip, Free (once a game).")
                tradeable = [c for c in p.hand if c.get("type") != "clutter"]
                menu_opts = [
                    {"key": "1", "label": "The Genuine Article", "cost": f"${price:,}", "effect": "See 2 rares, keep 1",
                     "button_label": f"Genuine Article · ${price:,} · Pick 1 of 2 rares",
                     "disabled": p.cash < price, "disabled_reason": (f"Need ${price - p.cash:,.0f} more" if p.cash < price else None)},
                    {"key": "2", "label": "Too Good to Be True", "cost": "$120", "effect": "Sealed card gamble",
                     "button_label": "Too Good to Be True · $120 · Sealed card",
                     "disabled": p.cash < 120, "disabled_reason": (f"Need ${120 - p.cash:,.0f} more" if p.cash < 120 else None)},
                    {"key": "3", "label": "Trade-In", "cost": "1 hand card", "effect": "Random uncommon",
                     "button_label": "Trade-In · 1 card · Random uncommon",
                     "disabled": not tradeable, "disabled_reason": ("No non-clutter card in hand" if not tradeable else None)},
                    {"key": "4", "label": "He Buys", "cost": "1 hand card", "effect": "Sell for $40/$80/$160",
                     "button_label": "Sell Card · 1 card · +$40 to $160",
                     "disabled": not tradeable, "disabled_reason": ("No non-clutter card in hand" if not tradeable else None)},
                ]
                if not s["tip_used"]:
                    menu_opts.append({
                        "key": "5", "label": "A Tip", "cost": "Free", "effect": "Next week's market",
                        "button_label": "Market Tip · Free · Once per game", "disabled": False, "disabled_reason": None,
                    })
                menu_opts.append({
                    "key": "", "label": "Walk On", "cost": "", "effect": "",
                    "button_label": "Walk On", "disabled": False, "disabled_reason": None,
                })
                _set_menu({
                    "id": "deck_barnaby",
                    "title": f"{self.sname}, Purveyor",
                    "subtitle": V.get("look", "") + f" Cash: {money(p.cash)}",
                    "input_mode": "buttons",
                    "options": menu_opts,
                })
                a = self.ask(" Deal (number), or Enter to walk on? ").strip()
                if a == "":
                    bye()
                    return
                if a == "1":
                    if p.cash < price:
                        self.say(f"   That's ${price:,}.")
                        continue
                    if pair is None or RL.on() is None:
                        rp = self._pool_for_act("rare", act)
                        pair = [copy.deepcopy(c) for c in self.rng.sample(rp, min(2, len(rp)))]
                    opts = pair
                    if self.vl("salesman", "sm_genuine"):
                        self.say("   " + self.vl("salesman", "sm_genuine"))
                    for i, c in enumerate(opts, 1):
                        self.say(f"     {i}. {c['name']}: {c.get('text', '')}")
                    _set_menu({
                        "id": "deck_barnaby_rare",
                        "title": "The Genuine Article",
                        "subtitle": f"Choose a rare card for ${price:,}.",
                        "input_mode": "buttons",
                        "options": [
                            {"key": str(i), "label": c["name"], "cost": f"${price:,}", "effect": c.get("text", ""),
                             "button_label": f"Buy {c['name']} · ${price:,}", "disabled": False, "disabled_reason": None}
                            for i, c in enumerate(opts, 1)
                        ] + [{"key": "", "label": "Neither", "cost": "", "effect": "", "button_label": "Neither", "disabled": False, "disabled_reason": None}],
                    })
                    b = self.ask(" Which one (1-2, Enter for neither)? ").strip()
                    if b in ("1", "2"):
                        chosen = opts[int(b) - 1]
                        p.cash -= price
                        p.add_card_to_deck(chosen)
                        self.log.append((self.week, f"You bought {chosen['name']} from {self.sname}. It was real."))
                        self.say(f"   {chosen['name']} goes into your deck.")
                        if gp and hasattr(gp, "record_event"):
                            gp.record_event(p, {
                                "type": "buy", "category": "barnaby", "item_id": chosen.get("id", ""),
                                "item": chosen["name"], "price": price,
                                "caption": f"You bought {chosen['name']} (-${price:,}).",
                            })
                        return
                    continue
                if a == "2":
                    if p.cash < 120:
                        self.say("   $120, friend.")
                        continue
                    p.cash -= 120
                    if self.vl("salesman", "sm_toogood"):
                        self.say("   " + self.vl("salesman", "sm_toogood"))
                    r = RL.roll(p, self.rng, 6, "Too Good to Be True",
                                "Roll your d6. 1 to 3 is a ticking watch, 4 or 5 an uncommon card, 6 a real rare.")
                    if r <= 3:
                        p.add_clutter("knockoff")
                        self.say("   " + (self.vl("salesman", "sm_toogood_knockoff") or "You open it at home.") + " Counterfeit Watch, Loudly Ticking: it's in your deck now. You can sell it on.")
                        self.log.append((self.week, f"{self.sname} sold you a 'rare'. It ticks, loudly."))
                        self._rumor(f"Somebody bought a sealed 'rare' from {self.sname}. Roz can hear it ticking from here.")
                        if gp and hasattr(gp, "record_event"):
                            gp.record_event(p, {
                                "type": "buy", "category": "barnaby", "item_id": "knockoff",
                                "item": "Sealed Card (Knockoff)", "price": 120,
                                "caption": "You bought a sealed card (-$120).",
                            })
                    else:
                        c = copy.deepcopy(self.rng.choice(self._pool_for_act("rare" if r == 6 else "uncommon", act)))
                        p.add_card_to_deck(c)
                        key = "sm_toogood_uncommon" if c.get("rarity") == "uncommon" else "sm_toogood_real"
                        self.say("   " + (self.vl("salesman", key) or self.vl("salesman", "sm_toogood_real") or "It's real.") + f" {c['name']} ({c['rarity']}).")
                        if gp and hasattr(gp, "record_event"):
                            gp.record_event(p, {
                                "type": "buy", "category": "barnaby", "item_id": c.get("id", ""),
                                "item": c["name"], "price": 120,
                                "caption": f"You bought {c['name']} (-$120).",
                            })
                    return
                if a in ("3", "4"):
                    cards = [c for c in p.hand if c.get("type") != "clutter"]
                    if not cards:
                        self.say("   Nothing in your hand he wants.")
                        continue
                    for i, c in enumerate(cards, 1):
                        self.say(f"     {i}. {c.get('name')}")
                    _set_menu({
                        "id": "deck_barnaby_card",
                        "title": "Trade-In" if a == "3" else "Sell a Card",
                        "subtitle": "Pick a card from your hand.",
                        "input_mode": "buttons",
                        "options": [
                            {"key": str(i), "label": c.get("name", ""), "cost": "",
                             "effect": ("Trade for uncommon" if a == "3" else f"Sell for ${40 * RARITY_N.get(c.get('rarity', 'common'), 1)}"),
                             "button_label": c.get("name", ""), "disabled": False, "disabled_reason": None}
                            for i, c in enumerate(cards, 1)
                        ] + [{"key": "", "label": "Cancel", "cost": "", "effect": "", "button_label": "Cancel", "disabled": False, "disabled_reason": None}],
                    })
                    b = self.ask(" Which card? ").strip()
                    if not (b.isdigit() and 1 <= int(b) <= len(cards)):
                        continue
                    c = cards[int(b) - 1]
                    p.hand.remove(c)
                    if a == "3":
                        n = copy.deepcopy(self.rng.choice(self._pool_for_act("uncommon", act)))
                        p.add_card_to_deck(n)
                        self.say("   " + (self.vl("salesman", "sm_tradein") or "He takes it.") + f" Your {c.get('name')} for {n['name']}.")
                        if gp and hasattr(gp, "record_event"):
                            gp.record_event(p, {"type": "buy", "category": "barnaby_trade", "item_id": n.get("id", ""), "item": n["name"], "price": 0, "caption": f"You traded {c.get('name')} for {n['name']}."})
                    else:
                        pay = 40 * RARITY_N.get(c.get("rarity", "common"), 1)
                        p.cash += pay
                        self.say("   " + (self.vl("salesman", "sm_buyback") or "") + f" ${pay} for your {c.get('name')}. It's gone for good.")
                        if gp and hasattr(gp, "record_event"):
                            gp.record_event(p, {"type": "buy", "category": "barnaby_sell", "item_id": c.get("id", ""), "item": c.get("name", ""), "price": -pay, "caption": f"You sold {c.get('name')} (+${pay})."})
                    return
                if a == "5" and not s["tip_used"]:
                    s["tip_used"] = True
                    self.peek_pending = True
                    self.say("   " + (self.vl("salesman", "sm_tip") or "He leans in.") + " (Listen to Sunday's Ticker: next week's market.)")
                    return
        finally:
            _set_menu(None)

    def _rumor(self, line):
        """The ticking-watch rumor makes the Ticker at most once an act (Shakespeare: it ran 3 times by week 11)."""
        act = self.act(self.week)
        if getattr(self, "_rumor_act", 0) != act:
            self._rumor_act = act
            self.ticker.append(line)

    def do_peek(self, rng, data, prices, week, roll_market):
        self.peek_pending = False
        if week >= data["meta"]["max_weeks"]:
            return
        r2 = random.Random()
        r2.setstate(rng.getstate())
        pc = dict(prices)
        swing = roll_market(r2, data, pc, is_boom_week=(week + 1 == 22))
        word = {1: "a crash", 2: "a dip", 3: "a dip", 10: "a rally", 11: "a rally", 12: "a boom"}.get(swing, "a quiet week")
        self.ticker.append(f"A note under your door, good handwriting: next week is {word}. " + ", ".join(f"{t} to ${pc[t]:,.0f}" for t in pc) + ".")

    def bot_clutter(self, p, rem, reserve):
        """Gandor's bot rule for playable clutter (6 hours to Push Through)."""
        for c in list(p.hand):
            if c.get("type") != "clutter":
                continue
            k = c.get("id")
            if k == "burnout" and rem >= 6:
                p.hand.remove(c)
                rem -= 6
            elif k == "hangry" and p.cash > reserve + 25:
                p.hand.remove(c)
                p.cash -= 25
            elif k == "overdue_bill" and p.cash > reserve + 120:
                p.hand.remove(c)
                p.cash -= 120
        return rem

    def play_clutter(self, p, card):
        k = card.get("id")
        if card in p.hand:
            p.hand.remove(card)                     # shredded
        if k == "knockoff":
            here = [q for q in self._alive_others(p) if q.pos == p.pos]
            if here:
                here[0].add_clutter("knockoff")
                p.cash += 40
                self.ticker.append(f"{self.nm(p)} sold a Counterfeit Watch to {here[0].name.split()[0]}. It ticks. Loudly.")
            else:
                p.cash += 20
            return
        cp = self.cp.get(k, {})
        if cp.get("clout"):
            p.standing = max(0, p.standing + cp["clout"])
        if cp.get("joy"):
            RL.over(p, joy=cp["joy"])
            p.bonus_joy = min(25, p.bonus_joy + cp["joy"])

    def hud(self, p, data):
        board = data["board_spaces"]
        d = _GB.BOARD.ahead(p.pos, self.vance)
        where = "here" if d == 0 else (f"{d} space{'s' if d > 1 else ''} ahead" if d <= _GB.BOARD.size // 2 else f"{_GB.BOARD.size - d} behind")
        return f" CITY    You: {board[p.pos]['name']}.  {self.sname}: {board[self.vance]['name']} ({where})."


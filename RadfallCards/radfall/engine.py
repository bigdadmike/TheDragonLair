"""RADFALL: the Card Game - the rules, with no window in it (GEM-343, NetRunner). Rules: Gandor v0.2.

The game is a generator. It stops whenever a player must decide something and hands out a Decision:
    {"pid", "kind", "prompt", "options": [{"label", "value", ...}], "multi"}
Answer with the index of an option (or a list of indexes when multi). The window, the text table and the bots
all drive it the same way: g.pending is the question, g.answer(i) moves on, g.over is set when someone has won.
"""
import itertools
import random
import re

from . import cards as C
from .lines import Lines, Named

SURV = C.SURV_TYPES
OWN_FROM = 3                                             # what a Chief's own people taught them works once a game, from this round on: on turn 1 there was nothing to weigh, by hand (0.4.32)
WAYS = 31                                                # 26: a Site that gives a Rad pays last, and "while this is ready" is asked of the toll (Gandor, 12-23). 29: an Icon can be attacked. 30: a Purge with nothing of yours to clean asks nothing. 31: a Site with a second use pays last
START_LIFE = {"story": 35, "thick": 30, "master": 25}
NAME_FIRST = ("Tactic", "Plan")      # these name their targets before the other side may answer (Gandor, 12-22 13:32)
AIMED = ("rad_kill", "unblock_mine", "unblock_attacker", "one_outrider", "rig_wakes", "ready_rig", "lock_kit", "lock_attacker", "lock_glowing", "copy_gear", "copy_surv", "break_rusty")


SLOTS = ["chief", "lieutenant", "warden", "relic1", "relic2", "kit", "rig", "banner1", "banner2", "icon"]
SLOT_NAME = {"chief": "Chief", "lieutenant": "Lieutenant", "warden": "Warden", "relic1": "Relic", "relic2": "Relic", "kit": "Chief's Kit",
             "rig": "Rig", "banner1": "Banner", "banner2": "Banner", "icon": "Icon", "gate": "the Gate", "well": "the Well"}


def kwn(keywords, name):
    """The number on a keyword (Hardened 2 -> 2), 1 for a bare keyword, 0 if absent."""
    best = 0                                             # its own number or its Gear's, whichever is bigger (GEM-581)
    for k in keywords:
        if k == name:
            best = max(best, 1)
        elif k.startswith(name + " "):
            n = k.split(" ")[-1]
            best = max(best, int(n) if n.isdigit() else 1)
    return best


def pt(s):
    m = re.match(r"([+-]\d+)/([+-]\d+)", s)
    return int(m.group(1)), int(m.group(2))


class Perm:
    def __init__(self, card, owner, slot=None, token=False, uid=0):
        self.uid = uid             # counted by the game it is in, so two games in one sitting never mix (GEM-585)
        self.card, self.owner, self.ctrl, self.slot, self.token = card, owner, owner, slot, token
        self.tapped = False
        self.sick = True
        self.damage = 0
        self.att = None            # gear: uid of the survivor it is on
        self.tp = self.tt = 0      # until the turn ends
        self.pp = self.pq = 0      # for good (counters)
        self.lock = False          # does not ready next Ready step
        self.rooted_used = False
        self.crewed = False
        self.hard_used = 0
        self.attacking = False
        self.at = None             # the Icon this attacker goes for; None: the player (0.4.29)
        self.blocking = None
        self.used = False
        self.entered = 0           # the turn number it arrived
        self.lender = None         # who it goes back to when the turn ends (borrowed control)
        self.rust = 0              # Rust counters (Jam). Three or more and it is Seized.
        self.eot = []              # keywords it has until the turn ends
        self.holds = []            # what this card locked away: [(owner, card id, slot)]. It comes back when this card leaves.
        self.stopped = None        # The Works Stop: whose next turn frees it
        self.miles = 0             # The Road Goes On
        self.loose = False         # a resource that waits for its player, not a card
        self.half = None           # Rust Baron: the second resource of this Scrap token
        self.was_gear = []         # the Gear it wore when it died, for their own "dies" lines

    @property
    def kind(self):
        return self.card["kind"]

    @property
    def name(self):
        return self.card["name"]


class Player:
    def __init__(self, idx, name, human, deck, life):
        self.idx, self.name, self.human, self.deckinfo = idx, name, human, deck
        self.life, self.rads, self.keys, self.debt = life, 0, 0, 0
        self.deck, self.hand, self.discard, self.exile = [], [], [], []
        self.cit = {s: {"id": deck["citadel"].get(s), "state": "zone"} for s in SLOTS if deck["citadel"].get(s)}
        self.ground = {"gate": deck.get("gate"), "well": deck.get("well")}
        self.vault = []
        self.site_played = False
        self.toll = 0
        self.reck = 0              # combat damage taken from an enemy Chief
        self.icon_cast = False
        self.mulligans = 0
        self.echo_next = set()     # "survivor" / "Tactic or Plan" / "card" / "all": what gains Echo when cast this turn
        self.echo_room = 0         # Anthem of the Mast: this many Echoes may wait this turn
        self.spells_cast = 0       # this turn, for the Toll House
        self.tactics_cast = 0      # this turn, for "the first Tactic each opponent casts costs more"
        self.rooted_spent = []     # cards whose Rooted save is used up for this game
        self.standing = False      # the Citadel was Standing at the start of this player's last turn
        self.complete = False      # every piece is in place right now (said in the log the moment it happens)
        self.shards = 0            # Shard tokens (Glass). Six at most.
        self.pool = []             # resources added by a card, waiting until the turn ends
        self.rad_ward = 0          # Shade-Cloth Weaver: this many lots of Rads are stopped this turn
        self.tolls = []            # Pell & Marrow: (more, whose doing) on every spell this turn
        self.spent_own = []                              # the story, what a people teaches its own Chief: which of the once-a-game ones are used
        self.stood = 0                                   # the story, Good company: how often somebody has got back up this game
        self.auction, self.auction_tax, self.auction_any = [], 2, False      # The Auctioneer: [(whose deck, card id)] turned over this turn
        self.free_open = False     # The Mirror Lock Opens: one Stockpile card without Keys
        self.later = []            # Cloning Vat: what comes in at the start of the next turn
        self.seeds = []            # cards locked away with Seed counters
        self.bled = []             # (turn number, Life) lost outside fights: how fast a slow drain is working (0.4.24)
        self.drew_blood = -1       # the last turn number on which this player's survivors hit the other in a fight
        self.echoes = []           # waiting Echoes (Choir): [{"card", "effects"}]


class Game(Lines):
    def __init__(self, deck_a, deck_b, names=("You", "Rival"), humans=(True, False), seed=1, difficulty="thick", dice="game", cards=None, factions=None, terms=None, ways=WAYS):
        self.cards = cards or C.load_cards()
        self.factions = factions or C.derive_factions(self.cards)
        self.rng = random.Random(seed)
        self.seed, self.difficulty, self.dice = seed, difficulty, dice
        self.ways = ways           # a game kept in an older build is played out by that build's ways (saves.rebuild), or its answers would not fit
        self.p = [Player(i, names[i], humans[i], d, START_LIFE[difficulty] if humans[i] else 30) for i, d in enumerate((deck_a, deck_b))]
        self.terms = terms or [{}, {}]                   # the story: {"life", "keys", "rads", "brain"} for each seat, more or fewer than usual, before the first card
        # and what the Chief has learned on the road (0.4.30): "look": Dig that many first, "again": free mulligans, "hand": more cards, "early": turns sooner for the Stockpile,
        # "chief", "lieutenant", "warden": that much off their cost (the Chief's first time only), "toll": that much off what the Chief's Toll grows by
        for pl, t in zip(self.p, self.terms):
            pl.life, pl.rads = max(1, pl.life + t.get("life", 0)), min(9, max(0, t.get("rads", 0)))
        if any(t.get("brain") for t in self.terms):      # and how hard the rival of a chapter thinks (bots.brain_of)
            self.brains = tuple(t.get("brain") or difficulty for t in self.terms)
        self.board = []
        self.log = []
        self.turn = 0              # index of the active player
        self.turn_no = 0
        self.over = None
        self.phase, self.blocks_set = "setup", False     # blocks_set: this turn's fight has its blockers, so what will happen can be shown
        self.pending = None
        self.unsupported_seen = set()
        self.no_attacks = -1       # the turn number on which nobody may attack (Lock the Stair)
        self.last_ctrl = None      # and whose it was
        self.source = None         # the card whose line is running: a Tactic can be stopped where an ability can't
        self.naming, self.named = False, None      # a target is being named as the card is played; the one that was named, for the line that runs now
        self.fizzled = False       # a Mirror Shield has cancelled the Tactic being played
        self.coming_back, self.at_end = [], []           # locked away by a card that has left; due when the turn ends
        self.weather, self.extra_fights = None, 0
        self.fights_done = False   # this turn's fights are behind us (the second Main step)
        self.last_target = None    # uid of the last survivor an effect of the card being played picked
        self.extra_turn = None
        self.uids = 0
        self.answers = []          # every answer given so far, as option numbers: with the seed they rebuild the game (saves.py)
        self._gen = self._run()
        self._advance(None)

    # ---------- driving ----------
    def _advance(self, ans):
        try:
            self.pending = self._gen.send(ans)
        except StopIteration:
            self.pending = None
            if not self.over:
                self.over = {"winner": None, "why": "the game stopped"}

    def answer(self, ans):
        assert self.pending is not None, "the game is over"
        d = self.pending
        self.answers.append(list(ans) if d["multi"] else ans)
        if d["multi"]:
            ans = [d["options"][i]["value"] for i in ans]
        else:
            ans = d["options"][ans]["value"]
        self._advance(ans)

    def ask(self, pid, kind, prompt, options, multi=False, show=None):
        """show: cards the player may read before answering (not choices)."""
        if not options and not multi:
            return None
        if True:                                         # the card file's words, plain costs, and "Collectors'" for "Collectors's"
            prompt = C.shown(prompt)
            for o in options:
                o["label"] = C.shown(o["label"])
        ans = yield {"pid": pid, "kind": kind, "prompt": prompt, "options": options, "multi": multi, "show": show or []}
        return ans

    def say(self, text):
        self.log.append(C.shown(text))

    # ---------- looking at the table ----------
    def opp(self, pid):
        return 1 - pid

    def mine(self, pid):
        return [x for x in self.board if x.ctrl == pid]

    def perm(self, uid):
        return next((x for x in self.board if x.uid == uid), None)

    def is_surv(self, x):
        return x.kind in SURV or (x.kind == "Rig" and x.crewed)

    def survivors(self, pid):
        return [x for x in self.mine(pid) if self.is_surv(x)]

    def seized(self, x):
        return x.kind in ("Gear", "Rig", "Outpost") and x.rust > 0 and (x.stopped is not None or x.rust >= C.RULES["seize_at"].get(x.kind, 3))

    def strikes_first(self, x):
        """Its own line, or a Gear it carries, says it deals damage first in fights."""
        for y in [x] + [g for g in self.board if g.att == x.uid and not self.seized(g)]:
            for e in y.card["effects"]:
                if e["do"] == "text" and C.TEXT["strikes_first"].match(" ".join(e["args"])):
                    return True
        return False

    def has_text(self, pid, key):
        """The first match of one of the plain-text lines the engine knows, on anything pid controls that is not Seized."""
        for y in self.mine(pid):
            if self.seized(y):
                continue
            for e in y.card["effects"]:
                if e["do"] == "text":
                    m = C.TEXT[key].match(" ".join(e["args"]))
                    if m:
                        return m
        return None

    def all_text(self, pid, key):
        """Every match of a plain-text line on what pid controls that is not Seized, one for each card that carries it."""
        out = []
        for y in self.mine(pid):
            if not self.seized(y):
                for e in y.card["effects"]:
                    m = C.TEXT[key].match(" ".join(e["args"])) if e["do"] == "text" else None
                    if m:
                        out.append(m)
        return out

    def keywords(self, x):
        extra = [k for g in self.board if g.att == x.uid and not self.seized(g) for k in g.card.get("grants", ())] + x.eot
        return x.card["keywords"] + extra if extra else x.card["keywords"]

    def crew_need(self, rig):
        less = -rig.rust
        for y in self.mine(rig.ctrl):
            for e in y.card["effects"]:
                if e["do"] == "text":
                    m = C.CREW_LESS.match(" ".join(e["args"]))
                    if m:
                        less += int(m.group(1))
        more = [int(m.group(1)) for m in self.all_text(self.opp(rig.ctrl), "crew_more")]
        if more and not C.RULES.get("crew_more_adds_up"):
            more = more[:1]                              # Gandor v0.4.1: two Rust Flats add up
        return max(1, int(rig.card.get("crew", 1)) - less + sum(more))

    def weary(self, x):
        """Arrived this turn, and nothing gives it Outrider."""
        return x.sick and self.is_surv(x) and not self.has(x, "Outrider")

    def has(self, x, kw):
        return kwn(self.keywords(x), kw) > 0

    def key_cost(self, pid, card):
        if self.p[pid].free_open:
            return 0                                     # The Mirror Lock Opens
        m = self.has_text(pid, "keys_less")
        k = card["cost"].get("keys", 1)
        return max(1, k - int(m.group(1))) if m else k

    def officers(self, pid):
        """Chief, Lieutenant and Warden in play: the three who can carry a Relic."""
        return [x for x in self.mine(pid) if x.owner == pid and x.slot in ("chief", "lieutenant", "warden")]

    def relic_bearers(self, pid):
        """Officers who may take a free Relic now. Gandor v0.3.4: free_relics_per_bearer (0 means no limit)."""
        most = int(C.RULES.get("free_relics_per_bearer", 0) or 0)
        off = self.officers(pid)
        if not most:
            return off
        return [s for s in off if sum(1 for g in self.mine(pid) if g.kind == "Gear" and g.att == s.uid and g.slot in ("relic1", "relic2") and g.owner == pid) < most]

    def relic_goes_to(self, pid, slot):
        """Who carries this Relic as it's called: (whoever it goes straight to, or None when you're asked; everybody who could)."""
        off = self.relic_bearers(pid) or self.officers(pid)
        host = next((s for s in off if s.slot == ("lieutenant" if slot == "relic1" else "warden")), None)
        return (host or (off[0] if len(off) == 1 else None)), off

    def stockpile_shut(self, pid):
        """Why the Stockpile can't be opened now, in a few words; '' when it can."""
        first = self.stockpile_from(pid)
        if self.round_no() < first:
            return "shut: it opens on turn %d" % first
        if self.chief(pid) is None and not self.has_text(pid, "open_anyway"):
            return "shut: no Chief in play"
        return ""

    def stockpile_from(self, pid):
        """The turn this side's Stockpile opens on."""
        return max(1, int(C.RULES.get("stockpile_opens_on_turn", 1) or 1) - self.terms[pid].get("early", 0))

    def round_no(self):
        return (self.turn_no + 1) // 2

    def push_on(self, turn_no):
        """The Last Push (Gandor, 0.4.17): how much harder the side whose turn it is strikes on that turn. A game nobody can end is a fault."""
        r = C.RULES.get("last_push") or {}
        first, n = int(r.get("from_round", 0) or 0), (turn_no + 1) // 2
        return 0 if not first or n < first else int(r.get("strike", 1)) * (1 + (n - first) // max(1, int(r.get("every", 1) or 1)))

    def push(self, pid):
        return self.push_on(self.turn_no) if pid == self.turn else 0

    def push_ahead(self, pid):
        """What each of pid's strikes gains by pid's next turn, over what it is now."""
        return self.push_on(self.turn_no + (2 if pid == self.turn else 1)) - self.push(pid)

    def chief(self, pid):
        return next((x for x in self.mine(pid) if x.slot == "chief" and x.owner == pid), None)

    def stats(self, x):
        if "power" not in x.card:
            return 0, 0
        try:
            p, t = int(x.card["power"]), int(x.card["toughness"])
        except ValueError:
            p = t = 0
        p, t = p + x.tp + x.pp, t + x.tt + x.pq
        last = self.p[x.ctrl].life <= 10
        for y in self.board:
            if y.ctrl != x.ctrl or not y.card.get("buffs") or (y.rust and self.seized(y)):
                continue
            for e in y.card["buffs"]:
                if e["on"] == "laststand" and not last:
                    continue
                a, b = pt(e["args"][0])
                who = e["args"][1] if len(e["args"]) > 1 else "all_own"
                if y.kind == "Gear":
                    if y.att == x.uid:
                        p, t = p + a, t + b
                elif who == "all_own" or (who == "own" and y is x):
                    p, t = p + a, t + b
        for y in self.board:
            cb = y.card.get("cbuffs")
            if not cb or y.ctrl != x.ctrl or (y.rust and self.seized(y)):
                continue
            for one in cb:
                if self.cbuff_on(y, one, x):
                    a, b = pt(one[2])
                    k = self.p[y.ctrl].rads // one[1] if one[0] == "rad_buff" else 1
                    p, t = p + a * k, t + b * k
        for e in x.card["effects"]:                          # Dredge Boss: bigger for each thing of theirs that is Seized
            m = C.TEXT["seized_pump"].match(" ".join(e["args"])) if e["do"] == "text" else None
            if m:
                n = sum(1 for y in self.board if y.ctrl != x.ctrl and y.kind in ("Gear", "Rig", "Outpost") and y.rust and self.seized(y))
                p, t = p + n * int(m.group(1)), t + n * int(m.group(2))
        if self.is_surv(x):                                  # The Red Rot: Rust on your Gear drags its bearer down
            m = self.has_text(self.opp(x.ctrl), "rust_sap")
            if m:
                n = sum(y.rust for y in self.board if y.att == x.uid and y.kind == "Gear")
                p, t = p - n * int(m.group(1)), t - n * int(m.group(2))
        if last:
            for e in x.card["effects"]:
                if e["on"] == "laststand" and e["do"] == "pump":
                    a, b = pt(e["args"][0])
                    p, t = p + a, t + b
        if self.weather and self.is_surv(x) and self.weather_now() == "ash":
            p -= 1
        if (self.is_surv(x) or x.kind == "Rig"):
            p += self.push(x.ctrl)
        return max(0, p), t

    def cbuff_on(self, y, one, x):
        """Does this "survivors with ..., Rigs, Saplings get +1/+1" line of y reach x?"""
        key, what, _ = one
        if key == "rad_buff":                                # Changed Matriarch Nera
            return self.is_surv(x)
        if key == "kw_buff_other":                           # Red Annie
            return x is not y and self.is_surv(x) and kwn(self.keywords(x), what) > 0
        if key == "kw_buff":
            return kwn(self.keywords(x), what) > 0
        if key == "name_buff":                               # "Survivors", "Rigs", or one or more card names ("Saplings and Bloomvine Tendrils")
            names = [w.strip().rstrip("s") for w in re.split(r",? and |, ", what)]
            return any((w == "Survivor" and self.is_surv(x)) or (w == "Rig" and x.kind == "Rig") or (w == "Gear" and x.kind == "Gear")
                       or x.name == w or x.name.rstrip("s") == w for w in names)
        if key == "gate_buff":
            return y.slot == "gate"
        host = self.perm(y.att) if y.att is not None else None   # lead_buff: the bearer of this Gear is attacking, and x is someone else
        return host is not None and host.attacking and host is not x and self.is_surv(x)      # a Rig with nobody on it is no survivor

    def stat_parts(self, x):
        """Why x's Strike and Guard are not what its card prints: [(whose doing, strike, guard)]. The sum is what stats() adds."""
        out = []

        def add(who, a, b):
            if a or b:
                out.append((who, a, b))
        if "power" not in x.card:
            return out
        add("until the turn ends", x.tp, x.tt)
        add("counters", x.pp, x.pq)
        last = self.p[x.ctrl].life <= 10
        for y in self.board:
            if y.ctrl != x.ctrl or (y.rust and self.seized(y)):
                continue
            for e in y.card.get("buffs") or ():
                if e["on"] == "laststand" and not last:
                    continue
                who = e["args"][1] if len(e["args"]) > 1 else "all_own"
                if (y.att == x.uid) if y.kind == "Gear" else (who == "all_own" or (who == "own" and y is x)):
                    add(y.name + (" (Last Stand)" if e["on"] == "laststand" else ""), *pt(e["args"][0]))
            for cb in y.card.get("cbuffs") or ():
                if self.cbuff_on(y, cb, x):
                    k = self.p[y.ctrl].rads // cb[1] if cb[0] == "rad_buff" else 1
                    add(y.name, pt(cb[2])[0] * k, pt(cb[2])[1] * k)
        for e in x.card["effects"]:
            m = C.TEXT["seized_pump"].match(" ".join(e["args"])) if e["do"] == "text" else None
            if m:
                n = sum(1 for y in self.board if y.ctrl != x.ctrl and y.kind in ("Gear", "Rig", "Outpost") and y.rust and self.seized(y))
                add("%d of theirs Seized" % n, n * int(m.group(1)), n * int(m.group(2)))
            if last and e["on"] == "laststand" and e["do"] == "pump":
                add("Last Stand", *pt(e["args"][0]))
        if self.is_surv(x) and self.weather_now() == "ash":
            add("Ash-Fall", -1, 0)
        if self.is_surv(x) or x.kind == "Rig":
            add("The Last Push", self.push(x.ctrl), 0)
        if self.is_surv(x):
            for y in self.mine(self.opp(x.ctrl)):
                m = next((m for e in y.card["effects"] if e["do"] == "text" for m in [C.TEXT["rust_sap"].match(" ".join(e["args"]))] if m), None)
                if m and not self.seized(y):
                    n = sum(q.rust for q in self.board if q.att == x.uid and q.kind == "Gear")
                    add("%s: Rust on its Gear" % y.name, -n * int(m.group(1)), -n * int(m.group(2)))
                    break
        return out

    def describe(self, x):
        p, t = self.stats(x)
        s = x.name
        if "power" in x.card and (x.kind != "Rig" or x.crewed):
            s += " %d/%d" % (p, t)
            if x.damage:
                s += " (%d damage)" % x.damage
        elif x.kind == "Rig":
            p0, t0 = self.stats(x)
            s += " (Rig %d/%d, Muscle %d)" % (p0, t0, self.crew_need(x))      # what it would fight with and what it costs to crew today (Rust Flats, Ewart)
        if x.rust:
            s += " [Seized, %d Rust]" % x.rust if self.seized(x) else " [%d Rust]" % x.rust
        if x.miles:
            s += " [%d Mile%s]" % (x.miles, "" if x.miles == 1 else "s")
        if x.tapped:
            s += " [spent]"
        gear = [g.name + ((" [Seized, %d Rust]" % g.rust if self.seized(g) else " [%d Rust]" % g.rust) if g.rust else "") for g in self.board if g.att == x.uid]
        if gear:                                         # Tally: Rust on carried Gear belongs on the board line
            s += " with " + ", ".join(gear)
        return s

    # ---------- resources ----------
    def sources(self, pid):
        out = [(x, x.card["makes"], x.card["any"]) for x in self.p[pid].pool]
        two = bool(self.p[pid].deckinfo) and any(x.token and x.name == "Scrap" for x in self.mine(pid)) and bool(self.lines_of(pid, "scrap_two"))
        for x in self.mine(pid):
            if x.tapped:
                continue
            if x.kind == "Site":
                out.append((x, x.card.get("makes", []), x.card.get("any", False)))
            elif (x.card.get("makes") or x.card.get("any")) and not self.seized(x) and not self.weary(x):
                out.append((x, x.card.get("makes", []), x.card.get("any", False)))
            elif x.token and x.name == "Scrap":
                out.append((x, [], True))
                if two:                                  # Rust Baron: the same token pays for one more
                    y = Perm(x.card, pid, None, True, -x.uid)
                    y.half = x
                    out.append((y, [], True))
        return out

    def plan_payment(self, pid, cost, extra=0, less=0, card=None):
        """Which sources to spend for this cost, or None. less: how much of it goes on Debt."""
        plan = self._plan(pid, cost, extra, less, card)
        if plan is None and less > 0 and cost.get("pips") and C.RULES.get("debt_covers_faction_cost"):
            for k in range(1, less + 1):                 # Gandor v0.4.1: Debt covers any part of the cost, a faction's resource too
                for off in sorted(set(itertools.combinations(sorted(f for f, n in cost["pips"].items() for _ in range(n)), k))):
                    pips = {f: n - off.count(f) for f, n in cost["pips"].items() if n > off.count(f)}
                    plan = self._plan(pid, dict(cost, pips=pips), extra, less - k, card)
                    if plan is not None:
                        return plan
        return plan

    def _plan(self, pid, cost, extra, less, card):
        """cost: {"generic", "pips"}. card: what is being paid for, for sources that only pay for some things."""
        pips = dict(cost.get("pips", {}))
        generic = max(0, cost.get("generic", 0) + extra - less)
        fits = lambda s: not s[0].card.get("only") or (card is not None and ((s[0].card["only"] == "Legends" and card["type"] in ("Legend", "Icon"))
                                                                              or (s[0].card["only"] == "Rigs" and card["kind"] == "Rig")))
        src = sorted([s for s in self.sources(pid) if fits(s)], key=lambda s: (not s[0].loose, 99 if s[2] else len(s[1]), 1 if s[0].token else 0, s[0].card.get("rad_on") is not None))
        used, plan = set(), []
        for f in sorted(pips, key=lambda f: sum(1 for s in src if f in s[1] or s[2])):
            for _ in range(pips[f]):
                pick = next((s for s in src if s[0].uid not in used and f in s[1]), None) or next((s for s in src if s[0].uid not in used and s[2]), None)
                if not pick:
                    return None
                used.add(pick[0].uid)
                plan.append((pick[0], f))
        rest = [s for s in src if s[0].uid not in used]
        rest.sort(key=lambda s: (not s[0].loose, 0 if s[0].half is not None and s[0].half.uid in used else 1, s[0].card.get("life_cost", 0), 1 if s[0].token else 0, 1 if s[0].kind != "Site" else 0, 99 if s[2] else len(s[1])))
        if len(rest) < generic:
            return None
        plan += [(s[0], None) for s in rest[:generic]]
        plan = self._fewest_rads(plan, src) if self.ways >= 26 else plan
        return self._keep_second_uses(plan, src) if self.ways >= 31 else plan

    @staticmethod
    def _keep_second_uses(plan, src):
        """A Site with a use of its own besides paying (The Mirror Lock, The Relay Mast) is left ready while a plain one can pay in its place
        (0.4.33 by hand: I cast a card, and the Lock that was to make me a Shard had paid for it with five Glassworks idle)."""
        makes = {s[0].uid: (s[1], s[2]) for s in src}
        second = lambda x: x.kind == "Site" and sum(1 for e in x.card["effects"] if e["on"] == "tap") > 1
        for i, (x, f) in enumerate(plan):
            if not second(x):
                continue
            spent = {y.uid for y, _ in plan}
            y = next((s[0] for s in src if s[0].kind == "Site" and s[0].uid not in spent and not s[0].loose and not second(s[0]) and (f is None or f in s[1]) and not s[2]
                      and len(s[1]) <= len(makes[x.uid][0]) and not s[0].card.get("life_cost") and s[0].card.get("rad_on") is None), None)
            if y is not None:
                plan[i] = (y, f)
        return plan

    @staticmethod
    def _fewest_rads(plan, src):
        """Gandor, 12-23: a Site that gives a Rad never pays with it while another can pay. Trades places inside the plan, or with a source left ready."""
        makes = {s[0].uid: (s[1], s[2]) for s in src}
        can = lambda x, f: f is None or f in makes[x.uid][0] or makes[x.uid][1]
        glows = lambda x, f: f is not None and x.card.get("rad_on") == f
        for i, (x, f) in enumerate(plan):
            if not glows(x, f):
                continue
            j = next((j for j, (y, h) in enumerate(plan) if j != i and can(y, f) and not glows(y, f) and can(x, h) and not glows(x, h)), None)
            if j is not None:
                y, h = plan[j]
                plan[i], plan[j] = (y, f), (x, h)
                continue
            spent = {y.uid for y, _ in plan}
            y = next((s[0] for s in src if s[0].uid not in spent and can(s[0], f) and not glows(s[0], f)), None)
            if y is not None:
                plan[i] = (y, f)
        return plan

    def pay(self, pid, plan):
        broken = {}
        for x, f in plan:
            if x.loose:
                self.p[pid].pool.remove(x)
            elif x.token and x.name == "Scrap":
                x = x.half or x
                broken[x.uid] = broken.get(x.uid, 0) + 1
                if x in self.board:
                    self.board.remove(x)
            else:
                x.tapped = True
                if f and x.card.get("rad_on") == f:
                    self.add_rads(pid, 1, x.name)
                if x.card.get("life_cost"):
                    self.hit_player(pid, x.card["life_cost"], x)
        spare = sum(1 for n in broken.values() if n == 1)
        if spare and self.lines_of(pid, "scrap_two"):
            self.loose(pid, spare, None)                 # half a token is left over: it waits until the turn ends
        self.check()

    def cost_parts(self, pid, card, slot=None):
        """What changes this card's cost today: [(more or less, whose doing)]."""
        if slot in ("relic1", "relic2"):
            return []
        me, foe, out = self.p[pid], self.opp(pid), []

        def look(key, ys, sign=1):
            for y in ys:
                if not self.seized(y):
                    for e in y.card["effects"]:
                        m = C.TEXT[key].match(" ".join(e["args"])) if e["do"] == "text" else None
                        if m:
                            out.append((sign * int(m.group(1)), y.name))
        if card["kind"] == "Gear":
            look("gear_less", self.mine(pid), -1)
        if me.spells_cast == 0 and card["kind"] != "Site":
            look("spell_tax", self.mine(foe))
        if card["kind"] != "Site":
            look("enter_tax", [y for y in self.mine(foe) if y.entered == self.turn_no])
        if card["kind"] == "Tactic" and me.tactics_cast == 0:
            look("tactic_tax", self.mine(foe))
        if card["kind"] != "Site" and not card["vault"]:
            out += list(me.tolls)
        if slot == "chief" and me.toll:
            out.append((me.toll, "the Chief has been cast before"))
        if slot in ("chief", "lieutenant", "warden", "rig") and self.terms[pid].get(slot) and not (slot == "chief" and me.toll):
            out.append((-self.terms[pid][slot], "what you've learned"))
        return out

    def cost_of(self, pid, card, slot=None):
        """(extra generic, free?) for casting this card from where it is."""
        return sum(n for n, _ in self.cost_parts(pid, card, slot)), slot in ("relic1", "relic2")

    # ---------- things that happen ----------
    def add_rads(self, pid, n, why="", src=None, on="", price=False):
        """src: the survivor it comes from, on: the moment (its attack, its hit), for Gear that stops Rads. price: these Rads pay for something, and are paid whole."""
        if n <= 0:
            return
        stop = self.rads_stopped(pid, src, on)
        if not stop and not price:                       # Gandor, 12-22 12:46: Gear about Rads takes 1 off each time, and two of them take 2
            worn = self.rads_less(pid)
            off = min(n, sum(k for _, k in worn))
            if off:
                n -= off
                names = " and ".join(y.name for y, _ in worn)
                if not n:
                    self.say("%s gets no Rads%s: %s." % (self.p[pid].name, (" from " + why) if why else "", names))
                    return
                self.say("%s would get %d Rads%s, and gets %d less: %s." % (self.p[pid].name, n + off, (" from " + why) if why else "", off, names))
        if not stop and self.p[pid].rad_ward:
            self.p[pid].rad_ward -= 1
            stop = "the Shade-Cloth"
        if stop:
            self.say("%s gets no Rads%s: %s." % (self.p[pid].name, (" from " + why) if why else "", stop))
            return
        self.p[pid].rads += n
        self.say("%s gets %d Rad%s%s (now %d)." % (self.p[pid].name, n, "" if n == 1 else "s", (" from " + why) if why else "", self.p[pid].rads))
        for y, _ in self.lines_of(self.opp(pid), "rad_life"):
            self.gain(y.ctrl, n)
            self.say("  %s." % y.name)
        for y, _ in self.lines_of(self.opp(pid), "rad_hurt"):
            self.hit_player(pid, n, y)

    def add_shards(self, pid, n):
        pl = self.p[pid]
        got = max(0, min(n, C.RULES["shard_cap"] - pl.shards))
        pl.shards += got
        if not got:                                      # 0.4.18 by hand: "makes 0 Shards", every turn
            self.say("%s already holds %d Shards, the most allowed." % (pl.name, pl.shards))
            return
        self.say("%s makes %d Shard%s (now %d%s)." % (pl.name, got, "" if got == 1 else "s", pl.shards, ", the most allowed" if pl.shards >= C.RULES["shard_cap"] else ""))

    def jam(self, x, n):
        x.rust += n
        if C.RULES.get("rust_stops_at_seized"):              # Gandor v0.4.1: Rust stops at the Seized number (2 on Gear, 3 on a Rig or Outpost)
            x.rust = min(x.rust, max(x.rust - n, C.RULES["seize_at"].get(x.kind, 3)))
        if self.seized(x) and x.kind == "Rig":
            x.crewed = False

    def shard_cost(self, pid, card):
        n = kwn(card["keywords"], "Shardcast")
        m = self.has_text(pid, "shard_less")
        return max(1, n - int(m.group(1))) if (n and m) else n

    def gain(self, pid, n):
        self.p[pid].life += n
        self.say("%s gains %d Life (now %d)." % (self.p[pid].name, n, self.p[pid].life))

    def draw(self, pid, n=1):
        pl = self.p[pid]
        for _ in range(n):
            if not pl.deck:
                self.over = {"winner": self.opp(pid), "why": "Starved: %s had to draw from an empty deck" % pl.name}
                return
            pl.hand.append(pl.deck.pop(0))

    def enter(self, card, pid, slot=None, token=False):
        self.uids += 1
        x = Perm(card, pid, slot, token, self.uids)
        own = self.p[pid]                                # once a game for each copy, even if it is cast again (GEM-581)
        x.rooted_used = (not token) and own.rooted_spent.count(card["id"]) >= max(1, own.deckinfo["main"].count(card["id"]))
        x.entered = self.turn_no
        if kwn(card["keywords"], "Outrider") or card["kind"] not in SURV + ("Rig",):
            x.sick = False
        if card["kind"] == "Site" and card.get("enters_tapped") and slot not in ("gate", "well"):
            x.tapped = True
        self.board.append(x)
        return x

    def make_token(self, pid, args):
        name = args[0].replace("_", " ")
        p, t = args[1].split("/")
        n, kws = 1, []
        for a in args[2:]:
            if re.fullmatch(r"x\d+", a):
                n = int(a[1:])
            else:
                kws.append(a.replace("_", " "))
        for _ in range(n):
            self.enter({"id": "token", "name": name, "type": "Survivor", "kind": "Survivor", "vault": False, "rarity": "T", "factions": [], "keywords": kws,
                        "effects": [], "power": p, "toughness": t, "cost": {"generic": 0, "pips": {}, "mv": 0}, "text": ", ".join(kws), "flavor": ""}, pid, token=True)
        self.say("%s puts %d %s token%s (%s/%s) into play." % (self.p[pid].name, n, name, "" if n == 1 else "s", p, t))
        self.add_rads(pid, n * kwn(kws, "Glow"), name)

    def scrap(self, pid):
        self.enter({"id": "token", "name": "Scrap", "type": "Token", "kind": "Token", "vault": False, "rarity": "T", "factions": [], "keywords": [], "effects": [],
                    "cost": {"generic": 0, "pips": {}, "mv": 0}, "text": "Spend and give up: one resource of any type.", "flavor": ""}, pid, token=True)

    def leave(self, x, dest="discard"):
        """Take a permanent off the table, with the Citadel's rules for where it goes."""
        if x not in self.board:
            return
        self.board.remove(x)
        self.coming_back += x.holds                      # Seal-Keeper, the Gate-Captain: what they held comes back (settle)
        x.holds = []
        for g in self.board:
            if g.att == x.uid:
                g.att = None
        own = self.p[x.owner]
        if x.token:
            return
        if x.slot == "chief":
            own.cit["chief"]["state"] = "zone"
            self.say("%s returns to %s's Citadel. The Toll is now %d more." % (x.name, own.name, own.toll))
            if self.round_no() >= 5 and self.stockpile_shut(x.owner) and any(not v["used"] for v in own.vault):
                self.say("  %s's Stockpile is shut until a Chief is in play." % own.name)      # 0.4.25 by hand: I counted on a Medkit I couldn't open
        elif x.slot in ("relic1", "relic2"):
            own.cit[x.slot]["state"] = "lost"
            own.exile.append(x.card["id"])
            self.say("%s, a Relic, is lost for good." % x.name)
        elif x.slot == "icon":
            own.cit["icon"]["state"] = "spent"
            self.say("%s returns to %s's Citadel and cannot be cast again." % (x.name, own.name))
        elif dest == "hand" and x.slot in ("lieutenant", "warden") and C.RULES.get("bounced_officer_returns_to_citadel"):
            own.cit[x.slot]["state"] = "zone"                # Gandor v0.3.7: no Citadel is shut out of Standing by one bounce
            self.say("%s goes back to %s's Citadel and can be cast from there again." % (x.name, own.name))
        elif dest == "hand":
            own.hand.append(x.card["id"])
        elif dest == "exile":
            own.exile.append(x.card["id"])
        else:
            own.discard.append(x.card["id"])

    def hurt(self, x, n):
        """Damage to a survivor, after Hardened."""
        h = kwn(self.keywords(x), "Hardened")
        if h:
            stop = min(n, max(0, h - x.hard_used))
            x.hard_used += stop
            n -= stop
        x.damage += n
        return n

    def hit_player(self, pid, n, src=None, combat=False):
        if n <= 0:
            return
        pl = self.p[pid]
        pl.life -= n
        if not combat and getattr(src, "ctrl", None) != pid:      # what we pay ourselves is no drain
            pl.bled.append((self.turn_no, n))
        self.say("%s takes %d%s (Life %d)." % (pl.name, n, (" from " + (src if isinstance(src, str) else src.name)) if src else "", pl.life))
        if combat and src is not None and src.slot == "chief" and src.owner != pid:
            pl.reck += n
            self.say("  The Reckoning against %s stands at %d of 15." % (pl.name, pl.reck))

    def check(self):
        """Deaths and the end of the game. Returns the 'die' work still to do as a list of (perm)."""
        died = []
        changed = True
        while changed:
            changed = False
            for x in list(self.board):
                if not self.is_surv(x) and "power" not in x.card:
                    continue
                if x.kind == "Rig" and not x.crewed and x.damage == 0:
                    continue
                p, t = self.stats(x)
                if x.damage >= t or t <= 0:
                    if self.has(x, "Rooted") and not x.rooted_used and t > 0:
                        x.rooted_used, x.damage, x.tapped = True, 0, False
                        self.p[x.owner].rooted_spent.append(x.card["id"])
                        self.say("%s is Rooted: it shrugs the damage off, once." % x.name)
                        continue
                    self.say("%s dies." % x.name)
                    if self.has(x, "Salvage"):
                        self.salvage(x)
                    self.wrecked(x)
                    x.was_gear = [g for g in self.board if g.att == x.uid and not self.seized(g)]
                    died.append(x)
                    self.leave(x)
                    changed = True
        if not self.over:
            lost = []
            for pl in self.p:
                why = None
                if pl.life <= 0:
                    why = "Last One Standing: %s is at %d Life" % (pl.name, pl.life)
                elif pl.reck >= 15:
                    why = "The Reckoning: a Chief has dealt %s 15 combat damage" % pl.name
                elif self.rads_end(pl):
                    why = "Glow Out: %s has 10 Rads" % pl.name
                if why:
                    lost.append((pl, why))
            if len(lost) == 2 and C.RULES.get("both_lose_at_once") == "draw":
                self.over = {"winner": None, "why": "A draw: both fall at once (%s; %s)" % (lost[0][1].split(": ", 1)[1], lost[1][1].split(": ", 1)[1])}
            elif lost:
                self.over = {"winner": self.opp(lost[0][0].idx), "why": lost[0][1]}
        if not self.over and getattr(self, "started", True):
            for pl in self.p:                            # Duet GEM-349: say it the moment a Citadel is complete, not a turn later
                now = self.stands(pl.idx)
                if now and not pl.complete:
                    self.say("%s's Citadel is complete (%s). If it is still complete at the start of %s's next turn it is Standing, and the turn after that it wins." % (pl.name, self.stands_words(), pl.name)
                             if C.RULES["citadel_stands"]["held_since_your_last_upkeep"] and not pl.standing else "%s's Citadel is complete (%s)." % (pl.name, self.stands_words()))
                elif pl.complete and not now:
                    self.say("%s's Citadel is no longer complete." % pl.name)
                pl.complete = now
        return died

    # ---------- targets ----------
    def targets(self, pid, what):
        o = self.opp(pid)
        opt = []
        if what in ("any", "surv", "attacker", "their"):
            for x in self.board:
                if not self.is_surv(x):
                    continue
                if what == "attacker" and not x.attacking:
                    continue
                if what == "their" and x.ctrl != o:
                    continue
                opt.append({"label": "%s (%s)" % (self.describe(x), self.p[x.ctrl].name), "value": ("perm", x.uid), "uid": x.uid, "tag": "target"})
        if what == "any":
            opt.append({"label": self.p[o].name + " (the player)", "value": ("player", o), "tag": "target"})
            opt.append({"label": self.p[pid].name + " (yourself)", "value": ("player", pid), "tag": "target"})
        if what == "own":
            for x in self.survivors(pid):
                opt.append({"label": self.describe(x), "value": ("perm", x.uid), "uid": x.uid, "tag": "target"})
        if what == "their_gear_rig":
            for x in self.board:
                if x.kind in ("Gear", "Rig") and x.ctrl == o:
                    opt.append({"label": "%s (%s)" % (self.describe(x), self.p[x.ctrl].name), "value": ("perm", x.uid), "uid": x.uid, "tag": "target"})
        if what in ("their_kit", "own_kit", "any_kit"):
            for x in self.board:
                if x.kind in ("Gear", "Rig", "Outpost") and (what == "any_kit" or (x.ctrl == o) == (what == "their_kit")):
                    opt.append({"label": "%s (%s)" % (self.describe(x), self.p[x.ctrl].name), "value": ("perm", x.uid), "uid": x.uid, "tag": "target"})
        if what == "gear_to_3":                          # Gandor, 12-23 11:34: their best Gear for nothing was too much
            return [q for q in self.targets(pid, "gear") if (lambda c: c["generic"] + sum(c["pips"].values()))(self.perm(q["value"][1]).card["cost"]) <= 3]
        if what in ("gear", "outpost", "rig"):
            kind = {"gear": "Gear", "outpost": "Outpost", "rig": "Rig"}[what]
            for x in self.board:
                if x.kind == kind and (x.ctrl == o if what != "rig" else x.ctrl == pid):
                    opt.append({"label": "%s (%s)" % (self.describe(x), self.p[x.ctrl].name), "value": ("perm", x.uid), "uid": x.uid, "tag": "target"})
        return [q for q in opt if q["value"][0] == "player" or not self.is_surv(self.perm(q["value"][1])) or not self.hidden_from(self.perm(q["value"][1]), pid, self.source)]

    def jammable(self, opt):
        """Gandor v0.4.1: Jam can't choose something already Seized."""
        if not C.RULES.get("rust_stops_at_seized"):
            return opt
        return [o for o in opt if not (o["value"][0] == "perm" and self.seized(self.perm(o["value"][1])))]

    def pick(self, pid, what, prompt, effect=None):
        opt = self.targets(pid, what)
        if effect and effect.get("do") == "jam":
            opt = self.jammable(opt)
        return (yield from self.aim(pid, opt, prompt, effect))

    # ---------- effects ----------
    def fire(self, x, trigger, ctx=None):
        """Run a permanent's effects for one trigger."""
        if self.seized(x):
            return
        for e in list(x.card["effects"]):
            if e["on"] == trigger and not self.over:
                yield from self.effect(e, x.ctrl, x, x.card, ctx or {})
        if trigger in ("attack", "hit", "block"):
            for g in [g for g in self.board if g.att == x.uid and not self.seized(g)]:
                for e in list(g.card["effects"]):
                    if e["on"] == trigger and not self.over:
                        yield from self.effect(e, g.ctrl, x, g.card, ctx or {})
        if trigger == "enter":
            g = kwn(self.keywords(x), "Glow")
            if g:
                self.add_rads(x.ctrl, g, x.name, x, "enter")

    def effect(self, e, pid, src, card, ctx):
        """Run one line. While it runs, self.source is the card it stands on."""
        was, self.source = self.source, card if card.get("kind") else None
        yield from self._effect(e, pid, src, card, ctx)
        self.source = was

    def _effect(self, e, pid, src, card, ctx):
        do, a = e["do"], e["args"]
        me, o = self.p[pid], self.opp(pid)
        name = card["name"]
        n = int(a[0]) if a and re.fullmatch(r"\d+", a[0]) else 0
        if do == "text":
            t = " ".join(a)
            key, m = C.more_line(t)
            if key:
                yield from self.run_line(key, m, e, pid, src, card, ctx)
            elif t == "Put a Scrap token into play.":
                self.scrap(pid)
                self.say("%s gets a Scrap token." % me.name)
            elif C.TEXT["lose_life"].match(t):
                m = C.TEXT["lose_life"].match(t)
                self.hit_player(o, int(m.group(1)), name)
                if m.group(2):
                    self.gain(pid, int(m.group(2)))
            elif C.TEXT["counter_self"].match(t):
                if src is not None and src in self.board:
                    src.pp, src.pq = src.pp + 1, src.pq + 1
                    self.say("%s grows to %d/%d." % ((src.name,) + self.stats(src)))
            elif C.TEXT["jam_all"].match(t):
                k = int(C.TEXT["jam_all"].match(t).group(1))
                hit = [x for x in self.board if x.ctrl == o and x.kind in ("Gear", "Rig", "Outpost")]
                for x in hit:
                    self.jam(x, k)
                self.say("%s: Jam %d on each of %s's Gear, Rigs and Outposts (%d of them)." % (name, k, self.p[o].name, len(hit)))
            elif C.TEXT["unrust"].match(t):
                opt = [q for q in self.targets(pid, "own_kit") if self.perm(q["value"][1]).rust]
                if opt:
                    v = yield from self.ask(pid, "target", "%s: take Rust off" % name, opt)
                    x = self.perm(v[1])
                    x.rust = 0 if C.TEXT["unrust"].match(t).group(1) == "all" else x.rust - 1
                    self.say("%s cleans %s (%d Rust left)." % (name, x.name, x.rust))
            elif C.TEXT["break_kit"].match(t):
                m = C.TEXT["break_kit"].match(t)
                rusty = bool(m.group(1) or m.group(2))
                opt = [q for q in self.targets(pid, "their_kit") if (not m.group(1) or self.seized(self.perm(q["value"][1])))
                       and not (rusty and not C.RULES["relic_destroyed_by_rust_effects"] and self.perm(q["value"][1]).slot in ("relic1", "relic2"))
                       and (not m.group(2) or self.perm(q["value"][1]).rust) and (m.group(0).find("Outpost") >= 0 or self.perm(q["value"][1]).kind != "Outpost")]
                for q in opt:
                    q["effect"] = {"do": "destroy", "args": ["kit"]}
                v = yield from self.aim(pid, opt, "%s: destroy" % name, {"do": "destroy", "args": ["kit"]})
                if v:
                    yield from self.destroy(self.perm(v[1]), name)
                if m.group(3):
                    self.add_shards(pid, int(m.group(3)))
            elif C.TEXT["all_purge"].match(t):
                m = C.TEXT["all_purge"].match(t)
                gone = 0
                for q in (pid, o):
                    k = self.p[q].rads if m.group(1) == "all Rads" else min(int(m.group(1)), self.p[q].rads)
                    self.p[q].rads -= k
                    gone += k
                self.say("%s: each player purges%s. %d Rad%s gone." % (name, " everything" if m.group(1) == "all Rads" else " " + m.group(1), gone, "" if gone == 1 else "s"))
                if "gain 1 Life" in t and gone:
                    self.gain(pid, gone)
                if "Destroy each survivor" in t:
                    for x in [x for x in self.board if self.is_surv(x) and (self.has(x, "Irradiate") or self.has(x, "Glow"))]:
                        yield from self.destroy(x, name)
            elif C.TEXT["terraform"].match(t):
                got = 0
                for cid in list(me.deck):
                    if got < 3 and self.cards[cid]["kind"] == "Site" and self.cards[cid]["rarity"] == "B":
                        me.deck.remove(cid)
                        self.enter(self.cards[cid], pid).tapped = False
                        got += 1
                self.rng.shuffle(me.deck)
                self.say("%s puts %d basic Site%s from the deck into play, ready." % (name, got, "" if got == 1 else "s"))
            elif C.TEXT["long_walk"].match(t):
                for x in [x for x in self.board if self.is_surv(x)]:
                    self.leave(x, "hand")
                self.extra_turn = pid
                self.say("%s: every survivor goes back to its owner's hand, and %s takes another turn after this one." % (name, me.name))
            elif C.TEXT["archive"].match(t):
                for _ in range(3):
                    if not me.deck:
                        break
                    seen, opt = set(), []
                    for i, cid in enumerate(me.deck):
                        if cid not in seen:
                            seen.add(cid)
                            opt.append({"label": self.cards[cid]["name"], "value": i, "card": self.cards[cid], "tag": "take"})
                    opt.sort(key=lambda q: q["label"])
                    i = yield from self.ask(pid, "search", "%s: take a card from your deck" % name, opt)
                    me.hand.append(me.deck.pop(i))
                self.rng.shuffle(me.deck)
                self.say("%s searches the deck for three cards." % me.name)
                self.add_rads(pid, int(C.TEXT["archive"].match(t).group(1)), name)
            elif C.TEXT["double_rust"].match(t):
                hit = [x for x in self.mine(o) if x.kind in ("Gear", "Rig", "Outpost") and x.rust]
                for x in hit:
                    self.jam(x, x.rust)
                self.say("%s doubles the Rust on %d of %s's things." % (name, len(hit), self.p[o].name))
            elif C.TEXT["kill_seized"].match(t):             # Miri's Scale Knife
                opt = [{"label": self.describe(y), "value": y.uid, "uid": y.uid, "tag": "target"} for y in self.board
                       if y.ctrl != pid and y.kind in ("Gear", "Rig") and y.rust and self.seized(y) and y.slot not in ("relic1", "relic2")]
                if opt:
                    v = opt[0]["value"]
                    if len(opt) > 1:
                        v = yield from self.ask(pid, "seized", "%s: destroy which Seized thing?" % name, opt)
                    y = self.perm(v)
                    yield from self.destroy(y, name)
            elif C.TEXT["free_crew"].match(t):               # Hitch Rider (Tally's list): a Rig is crewed for the turn, and nobody is spent for it
                rigs = [r for r in self.mine(pid) if r.kind == "Rig" and not r.crewed and not self.seized(r)]
                if rigs:
                    r = rigs[0]
                    if len(rigs) > 1:
                        v = yield from self.ask(pid, "rig", "%s: work which Rig?" % name, [{"label": self.describe(q), "value": q.uid, "uid": q.uid, "tag": "crew"} for q in rigs])
                        r = self.perm(v)
                    r.crewed = True
                    self.say("%s works %s alone. Nobody is spent for it." % (name, r.name))
            elif C.TEXT["anthem"].match(t):
                me.echo_next.add("all")
                me.echo_room = {"two": 2, "three": 3, "four": 4}.get(C.TEXT["anthem"].match(t).group(1), 3)
                self.say("%s: every card %s casts this turn gains Echo." % (name, me.name))
            elif C.TEXT["temp_control"].match(t):
                m = C.TEXT["temp_control"].match(t)
                if m.group(1) == "Gear":
                    opt = self.targets(pid, "gear")
                else:
                    opt = [q for q in self.targets(pid, "their") if self.stats(self.perm(q["value"][1]))[0] <= int(m.group(2)) and not self.has(self.perm(q["value"][1]), "Rooted")]
                for q in opt:
                    q["effect"] = {"do": "steal", "args": []}
                v = yield from self.aim(pid, opt, "%s: take until the turn ends" % name, {"do": "steal", "args": []})
                if v:
                    x = self.perm(v[1])
                    x.lender = x.lender if x.lender is not None else x.ctrl
                    if x.kind == "Gear":
                        x.follows = False
                    for gg in self.board:                    # Gandor v0.3.7: Gear on a borrowed survivor works for whoever holds it, and goes home with it
                        if gg.att == x.uid and gg.kind == "Gear":
                            gg.lender = gg.lender if gg.lender is not None else gg.ctrl
                            gg.ctrl, gg.follows = pid, True
                    x.ctrl = pid
                    if x.attacking or x.blocking is not None:
                        self.say("%s changes sides and leaves the fight." % x.name)
                    x.attacking, x.blocking = False, None    # Duet GEM-349: it must not go on to hit its new side
                    if x.kind == "Gear":
                        x.att = None
                    if m.group(3):
                        x.tapped = False
                    x.sick = not (m.group(4) or self.has(x, "Outrider")) if self.is_surv(x) else False
                    self.say("%s takes %s until the turn ends." % (me.name, x.name))
            elif C.TEXT["debt_drain"].match(t):
                m = C.TEXT["debt_drain"].match(t)
                if self.p[o].debt:
                    self.hit_player(o, int(m.group(1)), name)
                    self.gain(pid, int(m.group(2)))
            elif C.TEXT["ledger"].match(t):
                m = C.TEXT["ledger"].match(t)
                if self.p[o].debt >= int(m.group(1)):
                    self.over = {"winner": pid, "why": "The Ledger Closes: %s owes %d Debt" % (self.p[o].name, self.p[o].debt)}
                else:
                    self.p[o].debt += int(m.group(2))
                    self.say("%s takes on %s Debt (now %d)." % (self.p[o].name, m.group(2), self.p[o].debt))
            elif C.TEXT["debt_scrap"].match(t):
                if self.p[o].debt:
                    self.scrap(pid)
                    self.say("%s collects a Scrap token from %s's Debt." % (me.name, self.p[o].name))
            elif C.TEXT["debt_rads"].match(t):
                self.add_rads(o, self.p[o].debt, name)
            elif C.TEXT["rad_bleed"].match(t):
                m = C.TEXT["rad_bleed"].match(t)
                if self.p[o].rads >= int(m.group(1)):
                    self.hit_player(o, int(m.group(2)), name)
            elif C.TEXT["no_attacks"].match(t):
                self.no_attacks = self.turn_no
                self.say("%s: nobody attacks this turn." % name)
                for x in self.board:
                    x.attacking = False
            elif C.TEXT["tithe"].match(t):
                opt = [{"label": self.describe(x) + (" (a Relic: lost for good)" if x.slot in ("relic1", "relic2") else ""), "value": x.uid, "uid": x.uid, "tag": "give"}
                       for x in self.mine(o) if x.kind in ("Gear", "Outpost")]
                if opt:
                    v = yield from self.ask(o, "give", "%s: give up a Gear or an Outpost" % name, opt)
                    x = self.perm(v)
                    self.say("%s gives up %s." % (self.p[o].name, x.name))
                    self.leave(x)
            elif any(C.TEXT[k].match(t) for k in ("toll_spell", "unless_pays", "attack_tax", "enter_tax", "open_anyway", "keys_less")):
                pass
            elif C.TEXT["debt_off"].match(t):
                if me.debt:
                    me.debt -= 1
                    self.say("%s clears a Debt counter (now %d)." % (me.name, me.debt))
            elif C.TEXT["debt_draw"].match(t):
                self.draw(pid, 1)
                me.debt += 1
                self.say("%s draws 1 and takes a Debt counter (now %d)." % (me.name, me.debt))
            elif C.TEXT["debt_bleed"].match(t):
                if self.p[o].debt:
                    self.hit_player(o, self.p[o].debt, name)
            elif C.TEXT["scraps"].match(t):
                k = {"two": 2, "three": 3}[C.TEXT["scraps"].match(t).group(1)]
                for _ in range(k):
                    self.scrap(pid)
                self.say("%s gets %d Scrap tokens." % (me.name, k))
            elif C.TEXT["rig_token"].match(t):
                m = C.TEXT["rig_token"].match(t)
                self.enter({"id": "token", "name": m.group(3), "type": "Rig", "kind": "Rig", "vault": False, "rarity": "T", "factions": [], "keywords": [], "effects": [],
                            "uses": [], "buffs": [], "cbuffs": [], "power": m.group(1), "toughness": m.group(2), "crew": int(m.group(4)),
                            "cost": {"generic": 0, "pips": {}, "mv": 0}, "text": "Crew %s" % m.group(4), "show": "Muscle %s" % m.group(4), "flavor": ""}, pid, token=True)
                self.say("%s puts a %s/%s %s Rig token into play." % (me.name, m.group(1), m.group(2), m.group(3)))
            elif C.TEXT["gain_outrider"].match(t):
                x = self.perm(self.last_target) if self.last_target else None
                if x is not None:
                    x.sick = False
                    self.say("%s can attack this turn." % x.name)
            elif C.TEXT["shrink_others"].match(t):
                a1, b1 = pt(C.TEXT["shrink_others"].match(t).group(1))
                for x in self.board:
                    if self.is_surv(x) and x is not src:
                        x.tp, x.tt = x.tp + a1, x.tt + b1
                self.say("%s: every other survivor gets %s until the turn ends." % (name, C.TEXT["shrink_others"].match(t).group(1)))
            elif C.TEXT["look_hand"].match(t):
                foe = self.p[o]
                self.say("%s looks at %s's hand." % (me.name, foe.name))
                yield from self.ask(pid, "look", "%s's hand: %s" % (foe.name, ", ".join(self.cards[c]["name"] for c in foe.hand) or "empty"),
                                    [{"label": "Seen", "value": None, "tag": "pass"}], show=[self.cards[c] for c in foe.hand])
            elif C.TEXT["look_top"].match(t):
                foe = self.p[o]
                if foe.deck:
                    c0 = self.cards[foe.deck[0]]
                    v = yield from self.ask(pid, "look", "%s: the top card of %s's deck is %s" % (name, foe.name, c0["name"]),
                                            [{"label": "Leave it there", "value": False, "card": c0, "tag": "pass"}, {"label": "Put it on the bottom", "value": True, "card": c0, "tag": "bottom"}])
                    if v:
                        foe.deck.append(foe.deck.pop(0))
                    self.say("%s looks at the top card of %s's deck%s." % (me.name, foe.name, " and buries it" if v else ""))
            elif any(C.TEXT[k].match(t) for k in ("kw_buff", "name_buff", "gate_buff", "lead_buff", "gear_less", "spell_tax", "sac_use")):
                pass
            elif C.TEXT["seized_draw"].match(t):
                if any(self.seized(x) for x in self.mine(o)):
                    self.draw(pid, 1)
                    self.say("%s draws 1." % me.name)
            elif C.TEXT["seized_bleed"].match(t):
                if any(self.seized(x) for x in self.mine(o)):
                    self.hit_player(o, int(C.TEXT["seized_bleed"].match(t).group(1)), name)
            elif C.TEXT["pay_use"].match(t) and e["on"] != "tap":            # "When this enters play, pay {2}: draw a card."
                m = C.TEXT["pay_use"].match(t)
                price = {"generic": int(m.group(1)), "pips": {}}
                if self.plan_payment(pid, price) is not None:
                    yes = yield from self.ask(pid, "may", "%s: %s?" % (name, t.rstrip(".")), [
                        {"label": "Pay {%s}" % m.group(1), "value": True, "tag": "pay"}, {"label": "No", "value": False, "tag": "pass"}])
                    if yes:
                        self.pay(pid, self.plan_payment(pid, price))
                        self.say("%s: %s pays {%s}." % (name, me.name, m.group(1)))
                        what = m.group(2)
                        eff = ({"do": "draw", "args": ["1"]} if what.startswith("draw") else {"do": "purge", "args": [m.group(3)]} if m.group(3) else
                               {"do": "shard", "args": [m.group(4)]} if m.group(4) else None)
                        if eff:
                            yield from self.effect(dict(eff, on=e["on"]), pid, src, card, ctx)
                else:
                    self.say("%s: %s can't pay {%s}." % (name, me.name, m.group(1)))
            elif C.TEXT["unblocked_if_equipped"].match(t):
                if src is not None and any(gg.att == src.uid and gg.kind == "Gear" and not self.seized(gg) for gg in self.board):
                    src.unblockable = self.turn_no
                    self.say("%s is carrying Gear: it can't be blocked this turn." % src.name)
            elif any(C.TEXT[k].match(t) for k in ("alone", "shard_less", "two_echoes", "no_scrub", "scrub_more", "crew_more", "no_rig_block", "break_dig", "tactic_tax",
                                                  "pay_use", "echo_next")):
                pass                                     # read where it matters, not when it fires
            elif C.SWEEP.match(t):
                gone = [x for x in self.board if self.is_surv(x) or x.kind in SURV + ("Gear", "Rig")]
                self.say("%s: every survivor, Gear and Rig is destroyed (%d cards)." % (name, len(gone)))
                for x in gone:
                    self.wrecked(x)
                    self.leave(x)
                for x in gone:
                    if self.has(x, "Salvage"):
                        self.salvage(x)
                    yield from self.fire_dead(x)
                n2 = C.SWEEP.match(t).group(1)
                if n2:
                    for q in (pid, o):
                        self.add_rads(q, int(n2), name)
            elif C.RETURN.match(t):
                m = C.RETURN.match(t)
                n = {"a": 1, "target": 1, "up to two": 2, "up to three": 3}[m.group(1)]
                want = SURV if m.group(2) == "survivor" else ("Gear",)
                for _ in range(n):
                    opt = [{"label": self.cards[c]["name"], "value": i, "card": self.cards[c], "tag": "take"} for i, c in enumerate(me.discard) if self.cards[c]["kind"] in want]
                    if not opt:
                        break
                    if n > 1:
                        opt = [{"label": "No more", "value": None, "tag": "pass"}] + opt
                    i = yield from self.ask(pid, "scrounge", "%s: take back from your discard pile" % name, opt)
                    if i is None:
                        break
                    self.say("%s takes %s back from the discard pile." % (me.name, self.cards[me.discard[i]]["name"]))
                    me.hand.append(me.discard.pop(i))
            elif not C.text_ok(card, t):
                self.unsupported_seen.add((card["id"], t))
        elif do == "damage":
            what = a[1] if len(a) > 1 else "any"
            less = self.walls(src, o)                    # Wind-Wall, against an Aloft survivor's own ability
            if what in ("each_opp", "opp"):
                self.hit_player(o, n - less, src or name)
            elif what in ("all_surv", "all_their"):
                for x in list(self.board):
                    if self.is_surv(x) and (what == "all_surv" or x.ctrl == o):
                        self.hurt(x, max(0, n - (less if x.ctrl == o else 0)))
                self.say("%s deals %d to %s." % (name, n, "every survivor" if what == "all_surv" else "each of %s's survivors" % self.p[o].name))
            else:
                t = yield from self.pick(pid, what, "%s: deal %d damage to" % (name, n), e)
                if t:
                    if t[0] == "player":
                        self.hit_player(t[1], n - (less if t[1] == o else 0), src or name)
                    else:
                        x = self.perm(t[1])
                        got = self.hurt(x, max(0, n - (less if x.ctrl == o else 0)))
                        self.say(("%s deals %d to %s." % (name, got, x.name)) if got else ("%s is Hardened and shrugs off %s." % (x.name, name)))
        elif do == "heal":
            t = yield from self.pick(pid, "own", "%s: mend up to %d damage on" % (name, n), e)
            if t:
                x = self.perm(t[1])
                x.damage = max(0, x.damage - n)
        elif do == "gain_life":
            self.gain(pid, n)
        elif do == "draw":
            self.draw(pid, n)
            self.say("%s draws %d." % (me.name, n))
        elif do == "shard":
            self.add_shards(pid, n)
        elif do == "echo_next":
            me.echo_next.add(a[0])
            self.say("%s: the next %s %s casts this turn gains Echo." % (name, a[0], me.name))
        elif do == "jam":
            t = yield from self.pick(pid, a[1] if len(a) > 1 else "their_kit", "%s: Jam %d on" % (name, n), e)
            if t:
                x = self.perm(t[1])
                self.jam(x, n)
                self.say("%s: Jam %d on %s (%d Rust%s)." % (name, n, x.name, x.rust, ", Seized" if self.seized(x) else ""))
        elif do == "purge":
            who = me
            foe = self.p[o]
            mine = me.rads > 0 or any(x.rust for x in self.mine(pid))
            if foe.rads > 0 and (mine or self.ways < 30):    # with nothing of your own to clean, the only other answer helps the rival (0.4.31): Gandor, rules section 11: Purge takes Rads from any ONE player you choose
                v = yield from self.ask(pid, "purge_who", "%s: Purge %d. Whose Rads?" % (name, n), [
                    {"label": "Yours (%d Rads%s)" % (me.rads, ", then Rust off your own things" if any(x.rust for x in self.mine(pid)) else ""), "value": pid, "tag": "self"},
                    {"label": "%s's (%d Rads)" % (foe.name, foe.rads), "value": o, "tag": "foe"}])
                who = self.p[v]
            took = min(n, who.rads)
            who.rads -= took
            if took:
                self.say("%s purges %d Rad%s from %s (now %d)." % (name, took, "" if took == 1 else "s", who.name, who.rads))
            left = n - took if who is me else 0              # Rust is only ever cleaned off your own things
            per = max(1, int(C.RULES.get("purge_per_rust_counter", 1) or 1))     # Gandor v0.3.4: 2 Purge for each Rust counter
            for x in sorted([x for x in self.mine(pid) if x.rust], key=lambda x: -x.rust):
                while left >= per and x.rust > 0:                  # what is left of a Purge scrubs Rust off your own things
                    x.rust -= 1
                    left -= per
                    self.say("%s scrubs a Rust counter off %s (%d left)." % (name, x.name, x.rust))
        elif do == "rads":
            what = a[1] if len(a) > 1 else "self"
            self.add_rads(pid if what == "self" else o, n, name, src, e["on"])
        elif do in ("pump", "buff") and e["on"] not in ("static", "laststand"):
            pa, pb = pt(a[0])
            who = a[1] if len(a) > 1 else "this"
            eot = "eot" in a
            if who == "this":
                xs = [src] if src is not None and src in self.board else []
            elif who == "all_own":
                xs = self.survivors(pid)
            else:
                t = yield from self.pick(pid, "surv" if who == "surv" else "own", "%s: give %s to" % (name, a[0]), e)
                xs = [self.perm(t[1])] if t else []
            for x in xs:
                if eot:
                    x.tp, x.tt = x.tp + pa, x.tt + pb
                else:
                    x.pp, x.pq = x.pp + pa, x.pq + pb
            if xs:
                self.say("%s: %s %s%s." % (name, ", ".join(x.name for x in xs) if len(xs) < 4 else "everybody", a[0], " until the turn ends" if eot else ""))
        elif do == "token":
            self.make_token(pid, a)
        elif do == "destroy":
            t = yield from self.pick(pid, "their" if a[0] == "surv" else a[0], "%s: destroy" % name, e)
            if t:
                yield from self.destroy(self.perm(t[1]), name)
        elif do == "bounce":
            if a[0] == "all_their":
                for x in [x for x in self.board if x.ctrl == o and self.is_surv(x) and not self.has(x, "Rooted")]:
                    self.leave(x, "hand")
                self.say("%s sends %s's survivors back to hand. The Rooted stay." % (name, self.p[o].name))
            else:
                t = yield from self.pick(pid, "their" if a[0] == "their" else "surv", "%s: return to its owner's hand" % name, e)
                if t:
                    x = self.perm(t[1])
                    if x.ctrl != pid and self.has(x, "Rooted"):
                        self.say("%s is Rooted and will not be moved." % x.name)
                    else:
                        self.say("%s sends %s back to hand." % (name, x.name))
                        self.leave(x, "hand")
        elif do == "tapx":
            lock = "lock" in a
            if a[0] == "all_their":
                xs = [x for x in self.board if x.ctrl == o and self.is_surv(x)]
            else:
                t = yield from self.pick(pid, "attacker" if a[0] == "attacker" else "their", "%s: who is spent?" % name, e)
                xs = [self.perm(t[1])] if t else []
            for x in xs:
                if self.has(x, "Rooted") and x.ctrl != pid:
                    self.say("%s is Rooted and will not be moved." % x.name)
            xs = [x for x in xs if x.ctrl == pid or not self.has(x, "Rooted")]      # 0.4.17 by hand: the log said "spends" as well
            out = [x for x in xs if x.attacking]
            for x in xs:
                x.tapped = True
                x.lock = x.lock or lock
                if x.attacking:
                    x.attacking = False
            if xs:
                self.say("%s spends %s%s." % (name, ", ".join(x.name for x in xs), " (it stays spent next turn)" if lock else ""))
                for x in out:
                    if not x.attacking:
                        self.say("%s is out of the fight." % x.name)
        elif do == "untap":
            if a[0] == "all_own":
                xs = self.survivors(pid)
            elif a[0] == "rig":
                xs = [x for x in self.mine(pid) if x.kind == "Rig" and x.tapped][:1]
            else:
                t = yield from self.pick(pid, "own", "%s: ready" % name, e)
                xs = [self.perm(t[1])] if t else []
            for x in xs:
                x.tapped = False
        elif do == "discard":
            who = pid if (len(a) > 1 and a[1] == "self") else o
            pl = self.p[who]
            for _ in range(n):
                if not pl.hand:
                    break
                opt = [{"label": self.cards[c]["name"], "value": i, "card": self.cards[c], "tag": "discard"} for i, c in enumerate(pl.hand)]
                i = yield from self.ask(who, "discard", "%s: discard a card" % name, opt)
                pl.discard.append(pl.hand.pop(i))
            self.say("%s discards %d." % (pl.name, n))
        elif do == "scrounge":
            top = me.deck[:n]
            opt = [{"label": "Take nothing", "value": None, "tag": "pass"}] + [
                {"label": self.cards[c]["name"], "value": i, "card": self.cards[c], "tag": "take"} for i, c in enumerate(top) if self.cards[c]["kind"] in ("Gear", "Site")]
            i = None
            if len(opt) > 1 or top and me.human:         # nothing to take: a person is still shown what they looked at (0.4.20 by hand: Salvage Diver came in without a word)
                i = yield from self.ask(pid, "scrounge", "%s: Scrounge %d. You see %s. %s" % (name, n, ", ".join(self.cards[c]["name"] for c in top),
                                        "Take a Gear or a Site" if len(opt) > 1 else "No Gear and no Site among them"), opt, show=[self.cards[c] for c in top])
            del me.deck[:len(top)]
            if i is not None:
                me.hand.append(top.pop(i))
                self.say("%s scrounges up a card." % me.name)
            elif top:
                self.say("%s scrounges and takes nothing." % me.name)
            me.deck += top
        elif do == "dig":
            top = me.deck[:n]
            del me.deck[:len(top)]
            if top:
                opt = [{"label": "%d. %s" % (i + 1, self.cards[c]["name"]), "value": i, "card": self.cards[c], "tag": "bottom"} for i, c in enumerate(top)]
                gone = yield from self.ask(pid, "dig", "%s: Dig %d. Top of your deck, in order: %s. Pick the ones to put on the bottom" % (
                    name, len(top), ", ".join(self.cards[c]["name"] for c in top)), opt, multi=True, show=[self.cards[c] for c in top])
                gone = set(gone or [])
                me.deck[:0] = [c for i, c in enumerate(top) if i not in gone]
                me.deck += [c for i, c in enumerate(top) if i in gone]
        elif do == "loose":
            yield from self.add_loose(pid, n, a[1], name)
        elif do == "keys":
            me.keys += n
            self.say("%s finds %d Key%s (now %d)." % (me.name, n, "" if n == 1 else "s", me.keys))
        elif do == "steal":
            t = yield from self.pick(pid, a[0], "%s: take control of" % name, e)
            if t:
                x = self.perm(t[1])
                x.ctrl, x.att = pid, None
                self.say("%s takes %s." % (me.name, x.name))
        elif do == "debt":
            who = o if (len(a) > 1 and a[1] == "opp") else pid
            self.p[who].debt += n
            self.say("%s takes on %d Debt (now %d)." % (self.p[who].name, n, self.p[who].debt))
        elif do == "sac":
            xs = [x for x in self.mine(pid) if x.kind == "Gear"]
            if xs:
                opt = [{"label": self.describe(x) + (" (a Relic: lost for good)" if x.slot in ("relic1", "relic2") else ""), "value": x.uid, "uid": x.uid, "tag": "give"} for x in xs]
                v = yield from self.ask(pid, "give", "%s: give up which Gear?" % name, opt)
                x = self.perm(v)
                self.say("%s gives up %s." % (me.name, x.name))
                self.leave(x)
        yield from self.settle()

    def fire_dead(self, x):
        for e in x.card["effects"]:
            if e["on"] == "die" and not self.over:
                yield from self.effect(e, x.ctrl, None, x.card, {"dead": x})
        for g in x.was_gear:
            for e in g.card["effects"]:
                if e["on"] == "die" and not self.over:
                    yield from self.effect(e, g.ctrl, None, g.card, {"dead": x, "gear": g})

    # ---------- casting ----------
    def castable(self, pid, speed):
        """Everything pid could cast or play right now. speed: 'main' | 'fast' | 'counter'."""
        me = self.p[pid]
        out = []

        def add(card, where, slot=None, idx=None):
            kind = card["kind"]
            fast = kind == "Tactic" or kwn(card["keywords"], "Ambush")
            is_counter = fast and any(e["do"] == "counter" for e in card["effects"])
            if card.get("blank"):
                return                                   # none of its lines run yet: not offered, so nobody pays for nothing
            if card["type"] in ("Legend", "Icon") and any(x.card["id"] == card["id"] for x in self.mine(pid)):
                return                                   # a Legend is one of a kind
            if self.barred(pid, card):
                return                                   # The Quarantined Psion
            if kind in ("Tactic", "Plan") and not is_counter and not self.has_aim(pid, card):
                return                                   # nothing to aim it at
            if speed == "counter" and not is_counter:
                return
            if speed == "fast" and not fast and not kwn(card["keywords"], "Shardcast"):
                return
            if speed != "counter" and is_counter:
                return                                   # it answers a card on its way (0.4.16: Read the Pane could be Shardcast into a fight at nothing)
            if kind == "Site":
                if speed != "main" or me.site_played or where == "auction":
                    return
                out.append({"label": "Play %s%s" % (card["name"], (" from the Citadel (%s)" % SLOT_NAME[slot]) if slot else ""), "value": ("site", where, slot if slot else idx),
                            "card": card, "tag": "site"})
                return
            if card["vault"]:
                kc = self.key_cost(pid, card)
                if (self.chief(pid) is None and not self.has_text(pid, "open_anyway")) or me.keys < kc:
                    return
                if self.round_no() < self.stockpile_from(pid):
                    return                               # Gandor v0.3.4: the Stockpile opens with The Run
                out.append({"label": "Open the Stockpile: %s (%s)" % (card["name"], "no Keys this once" if me.free_open else "%d Key%s" % (kc, "" if kc == 1 else "s")),
                            "value": ("cast", where, idx, 0), "card": card, "tag": "cast", "keys": kc})
                return
            sc = self.shard_cost(pid, card)
            if sc and me.shards >= sc and where == "hand" and (speed != "counter" or is_counter):
                out.append({"label": "Shardcast %s (break %d Shard%s)" % (card["name"], sc, "" if sc == 1 else "s"), "value": ("cast", where, idx, 0, sc),
                            "card": card, "tag": "cast", "shardcast": sc})
            if speed == "fast" and not fast:
                return
            extra, free = self.cost_of(pid, card, slot)
            extra += me.auction_tax if where == "auction" else 0
            price = self.auction_price(pid, card, where, idx)
            if slot in ("relic1", "relic2") and C.RULES["relic_free_cast_needs_bearer"] and not self.relic_bearers(pid):
                return                                   # an heirloom is carried, not left at the gate
            debt = kwn(card["keywords"], "Debt")
            if free or self.plan_payment(pid, price, extra, card=card) is not None:
                lab = "Cast %s" % card["name"]
                if where == "auction":
                    lab += " from %s deck (%d more)" % ("your" if me.auction[idx][0] == pid else "%s's" % self.p[me.auction[idx][0]].name, me.auction_tax)
                if slot:
                    lab += " from the Citadel (%s%s)" % (SLOT_NAME[slot], ", free" if free else (", Toll +%d" % extra if extra > 0 else (", costs %d less" % -extra if extra < 0 else "")))
                if kwn(card["keywords"], "Echo"):
                    pl_ = self.p[pid]
                    room = max(2 if self.has_text(pid, "two_echoes") else 1, pl_.echo_room)
                    if len(pl_.echoes) >= room:          # Duet: you should know before you cast, not from the log after
                        lab += " (the Echo of %s will fade)" % pl_.echoes[0]["card"]["name"]
                out.append({"label": lab, "value": ("cast", where, slot if slot else idx, 0), "card": card, "tag": "cast", "slot": slot})
            elif debt and self.plan_payment(pid, price, extra, less=debt, card=card) is not None:
                out.append({"label": "Cast %s on Debt %d" % (card["name"], debt), "value": ("cast", where, slot if slot else idx, debt), "card": card, "tag": "cast", "slot": slot})

        seen = set()
        for i, cid in enumerate(me.hand):
            if cid in seen:
                continue
            seen.add(cid)
            add(self.cards[cid], "hand", idx=i)
        for slot, st in me.cit.items():
            if st["state"] == "zone" and not (slot == "icon" and me.icon_cast):
                add(self.cards[st["id"]], "citadel", slot=slot)
        if speed == "main" and not me.site_played:
            for slot in ("gate", "well"):
                if me.ground.get(slot):
                    add(self.cards[me.ground[slot]], "ground", slot=slot)
        for i, v in enumerate(me.vault):
            if not v["used"]:
                add(self.cards[v["id"]], "vault", idx=i)
        for i, (q, cid) in enumerate(me.auction):        # The Auctioneer: for as long as it is still on top
            if self.p[q].deck and self.p[q].deck[0] == cid:
                add(self.cards[cid], "auction", idx=i)
        return out

    def auction_price(self, pid, card, where, idx):
        """The card's own cost; for a card The Auctioneer turned over on the other deck, the same number of any resource, when its line says so."""
        me = self.p[pid]
        if where != "auction" or not me.auction_any or me.auction[idx][0] == pid:
            return card["cost"]
        c = card["cost"]
        return dict(c, generic=c["generic"] + sum(c["pips"].values()), pips={})

    def do_cast(self, pid, val):
        what, where, key = val[0], val[1], val[2]
        debt = val[3] if len(val) > 3 else 0
        shardcast = val[4] if len(val) > 4 else 0
        me, o = self.p[pid], self.opp(pid)
        if what == "site":
            if where == "ground":
                card = self.cards[me.ground[key]]
                me.ground[key] = None
                x = self.enter(card, pid, slot=key)
            else:
                card = self.cards[me.hand.pop(key)]
                x = self.enter(card, pid)
            me.sites_left = getattr(me, "sites_left", 1) - 1
            me.site_played = me.sites_left <= 0
            self.say("%s plays %s." % (me.name, card["name"]))
            yield from self.fire(x, "enter")
            return
        price = self.auction_price(pid, self.cards[me.auction[key][1]], where, key) if where == "auction" else None
        slot, home = None, me                            # home: whose card it is, and so whose discard pile it goes to
        if where == "hand":
            card = self.cards[me.hand.pop(key)]
        elif where == "auction":
            home = self.p[me.auction[key][0]]
            card = self.cards[home.deck.pop(0)]
            me.auction = []
        elif where == "citadel":
            slot = key
            card = self.cards[me.cit[slot]["id"]]
        else:
            card = self.cards[me.vault[key]["id"]]
            me.vault[key]["used"] = True
        if card["vault"]:
            me.keys -= self.key_cost(pid, card)
            me.free_open = False
            self.say("%s opens the Stockpile: %s (%d Key%s left)." % (me.name, card["name"], me.keys, "" if me.keys == 1 else "s"))
        else:
            extra, free = self.cost_of(pid, card, slot)
            extra += me.auction_tax if where == "auction" else 0
            if shardcast:
                me.shards -= shardcast
                self.say("%s breaks %d Shard%s and casts %s." % (me.name, shardcast, "" if shardcast == 1 else "s", card["name"]))
            else:
                if not free:
                    self.pay(pid, self.plan_payment(pid, price or card["cost"], extra, less=debt, card=card))
                    if self.over:
                        return
                if debt:
                    me.debt += debt
                self.say("%s casts %s%s%s." % (me.name, card["name"], (" from the Citadel" if slot else ""), (" on Debt %d" % debt) if debt else ""))
                if card["kind"] == "Gear":                   # Hobday's Honest Barrel: whenever you cast Gear, gain Life
                    for y in self.mine(pid):
                        for e2 in y.card["effects"]:
                            m2 = C.TEXT["gear_less"].match(" ".join(e2["args"])) if e2["do"] == "text" else None
                            if m2 and m2.group(2) and not self.seized(y):
                                self.gain(pid, int(m2.group(2)))
                                self.say("  %s: %s gains %s Life." % (y.name, me.name, m2.group(2)))
        ctx = {}
        if card["cost"].get("x"):                        # Overload: X is whatever you still have
            most = 0 if shardcast else len(self.sources(pid))
            opt = [{"label": "X is %d" % i, "value": i, "tag": "x"} for i in range(most + 1) if i == 0 or self.plan_payment(pid, {"generic": i, "pips": {}}) is not None]
            ctx["x"] = yield from self.ask(pid, "x", "%s: how much is X? You pay it now, on top of the cost" % card["name"], opt)
            if ctx["x"]:
                self.pay(pid, self.plan_payment(pid, {"generic": ctx["x"], "pips": {}}))
                self.say("%s pays %d for X." % (me.name, ctx["x"]))
        if card["kind"] == "Tactic":
            me.tactics_cast += 1
        me.spells_cast += 1
        if slot:
            me.cit[slot]["state"] = "play"
            if slot == "chief":
                me.toll += max(0, 2 - self.terms[pid].get("toll", 0))
            if slot == "icon":
                me.icon_cast = True
        kind = card["kind"]
        for y, m in self.lines_of(o, "spell_cut"):       # The Ring Takes Its Cut
            price, paid = {"generic": int(m.group(1)), "pips": {}}, False
            if self.plan_payment(pid, price) is not None:
                paid = yield from self.ask(pid, "cut", "%s: pay %s, or %s draws a card?" % (y.name, m.group(1), self.p[o].name),
                                           [{"label": "Pay %s" % m.group(1), "value": True, "tag": "pay"}, {"label": "Let them draw", "value": False, "tag": "pass"}])
            if paid:
                self.pay(pid, self.plan_payment(pid, price))
                self.say("%s: %s pays %s." % (y.name, me.name, m.group(1)))
            else:
                self.draw(o, 1)
                self.say("%s: %s draws a card." % (y.name, self.p[o].name))
        if self.over:
            return
        named = (yield from self.name_targets(pid, card, ctx)) if kind in NAME_FIRST else {}
        at = [self.target_name(v) for v in named.values() if v]
        # the other player may answer a Tactic or a Plan
        if kind in ("Tactic", "Plan") and not any(e["do"] == "counter" for e in card["effects"]):
            answers = self.castable(o, "counter") + self.abilities(o, "counter")
            if answers:
                opt = [{"label": "Let it happen", "value": None, "tag": "pass"}] + answers
                for a in opt:
                    a["against"] = card
                for a in opt:
                    a["at"] = [v for v in named.values() if v]
                v = yield from self.ask(o, "counter", "%s casts %s%s. Answer it?" % (me.name, card["name"], " on " + " and ".join(at) if at else ""), opt, show=[card])
                if v is not None:
                    price, paid = None, False            # a Toll: the caster may pay this much to keep the card
                    if v[0] == "ability":
                        x = self.perm(v[1])
                        price = x.card["uses"][v[2]]["toll"]
                        x.tapped = True
                        self.say("%s uses %s: Toll %d on %s." % (self.p[o].name, x.name, price, card["name"]))
                    else:
                        ans = self.cards[self.p[o].hand[v[2]]] if v[1] == "hand" else (self.cards[self.p[o].vault[v[2]]["id"]] if v[1] == "vault" else None)
                        yield from self.do_cast(o, v)
                        for e in (ans["effects"] if ans else []):
                            m = C.TEXT["unless_pays"].match(" ".join(e["args"])) if e["do"] == "text" else None
                            if m:
                                price = int(m.group(1))
                            if e["do"] == "text" and C.TEXT["unless_gear"].match(" ".join(e["args"])):
                                gear = [q for q in self.mine(pid) if q.kind == "Gear"]
                                u = None
                                if gear:
                                    u = yield from self.ask(pid, "ransom", "%s: give %s a Gear to keep %s, or let it be cancelled?" % (ans["name"], self.p[o].name, card["name"]), [
                                        {"label": "Let it go", "value": None, "tag": "pass", "against": card}] + [
                                            {"label": "Give " + self.describe(q) + (" (a Relic)" if q.slot in ("relic1", "relic2") else ""), "value": q.uid, "uid": q.uid, "tag": "give"} for q in gear])
                                if u is not None:
                                    q = self.perm(u)
                                    q.ctrl, q.att, paid = o, None, True
                                    self.say("%s gives %s to %s. %s goes ahead." % (me.name, q.name, self.p[o].name, card["name"]))
                    if price is not None and self.plan_payment(pid, {"generic": price, "pips": {}}) is not None:
                        paid = yield from self.ask(pid, "toll", "Pay {%d} to keep %s, or let it be cancelled?" % (price, card["name"]),
                                                   [{"label": "Pay {%d}" % price, "value": True, "tag": "pay"}, {"label": "Let it go", "value": False, "tag": "pass"}])
                        if paid:
                            self.pay(pid, self.plan_payment(pid, {"generic": price, "pips": {}}))
                            self.say("%s pays the Toll of %d. %s goes ahead." % (me.name, price, card["name"]))
                    if not paid:
                        self.say("%s is cancelled." % card["name"])
                        if where in ("hand", "auction"):
                            home.discard.append(card["id"])
                        return
        if kind in ("Tactic", "Plan"):
            self.fizzled, seed = False, None
            for i, e in enumerate(card["effects"]):
                if e["on"] == "cast" and e["do"] == "text":
                    seed = seed or C.TEXT["seed"].match(" ".join(e["args"]))
                if e["on"] == "cast" and e["do"] != "counter" and not self.over and not self.fizzled:
                    self.named = [named[i]] if i in named else None
                    yield from self.effect(e, pid, None, card, dict(ctx))
                    self.named = None
            if not self.fizzled:
                self.leave_echo(pid, card, "cast", ctx)
            if seed:                                     # it is locked away, not discarded, and grows there
                me.seeds.append({"card": card, "n": 1, "need": int(seed.group(1)), "life": int(seed.group(2))})
                self.say("%s is locked away with a Seed counter on it." % card["name"])
            elif where in ("hand", "auction"):
                home.discard.append(card["id"])
            return
        x = self.enter(card, pid, slot=slot)
        x.owner = home.idx
        if kind == "Gear":
            host = None
            if slot in ("relic1", "relic2"):
                host, off = self.relic_goes_to(pid, slot)
                if host is None and off:
                    opt = [{"label": self.describe(s), "value": s.uid, "uid": s.uid, "tag": "target", "effect": {"do": "buff", "args": []}} for s in off]
                    v = yield from self.ask(pid, "target", "%s: who carries it?" % card["name"], opt)
                    host = self.perm(v)
            if host:
                x.att = host.uid
                self.say("  %s goes straight onto %s." % (card["name"], host.name))
        yield from self.fire(x, "enter")
        if kind in SURV:
            self.leave_echo(pid, card, "enter")
        elif "card" in me.echo_next and kind != "Site" and not card["vault"]:      # 0.4.31 by hand: an Old Billboard went down after the Copper Baton, and nobody said a word
            self.say("No Echo takes hold on %s. It waits for %s's next Tactic, Plan or survivor this turn." % (card["name"], me.name))
        for e in card["effects"]:
            if e["on"] == "cast" and not self.over:
                yield from self.effect(e, pid, x, card, {})
        yield from self.settle()

    def names_one(self, e):
        """Does this line ask for one target, before it does anything else?"""
        d, a = e["do"], e["args"]
        if d == "text":
            t = " ".join(a)
            return (C.more_line(t)[0] in AIMED) or bool(C.TEXT["break_kit"].match(t) or C.TEXT["temp_control"].match(t))
        if d == "damage":
            return (a[1] if len(a) > 1 else "any") not in ("each_opp", "opp", "all_surv", "all_their")
        if d in ("pump", "buff"):
            return len(a) > 1 and a[1] not in ("this", "all_own")
        if d in ("bounce", "tapx"):
            return a[0] != "all_their"
        if d == "untap":
            return a[0] not in ("all_own", "rig")
        return d in ("heal", "jam", "destroy", "steal")

    def name_targets(self, pid, card, ctx):
        """Gandor, 12-22 13:32: a target is named when the card is played, before the other side answers. {which line: its target, or None when there was none}"""
        got = {}
        if any(e["do"] == "counter" for e in card["effects"]):
            return got
        for i, e in enumerate(card["effects"]):
            if e["on"] != "cast" or not self.names_one(e):
                continue
            was, self.naming = self.source, True
            try:
                yield from self.effect(e, pid, None, card, dict(ctx))
            except Named as n:                           # stopped the moment the target is known: nothing has happened yet
                got[i] = n.value
            finally:
                self.source, self.naming = was, False
        return got

    def target_name(self, v):
        return self.p[v[1]].name if v[0] == "player" else self.perm(v[1]).name

    def has_aim(self, pid, card):
        """False when a Tactic or Plan needs a target and there is none."""
        was, self.source = self.source, card
        try:
            return self._has_aim(pid, card)
        finally:
            self.source = was

    def _has_aim(self, pid, card):
        if any(e["on"] == "cast" and e["do"] == "text" and C.TEXT["debt_bleed"].match(" ".join(e["args"])) for e in card["effects"]) \
                and not self.p[self.opp(pid)].debt:
            return False                                 # Call in the Debt with no Debt to call in
        for e in card["effects"]:
            if e["on"] != "cast":
                continue
            d, a = e["do"], e["args"]
            what = None
            if d == "text" and C.more_line(" ".join(a))[0]:
                return self.line_aim(pid, " ".join(a))
            if d in ("destroy",):
                what = "their" if a[0] == "surv" else a[0]
            elif d == "bounce" and a[0] != "all_their":
                what = "their" if a[0] == "their" else "surv"
            elif d == "tapx" and a[0] != "all_their":
                what = "attacker" if a[0] == "attacker" else "their"
            elif d in ("steal", "jam"):
                what = a[0] if d == "steal" else (a[1] if len(a) > 1 else "their_kit")
            elif d in ("pump", "buff") and len(a) > 1 and a[1] in ("own", "surv"):
                what = a[1]
            elif d == "heal":
                what = "own"
            elif d == "sac":
                return any(x.kind == "Gear" for x in self.mine(pid))
            if what is not None:
                return bool(self.targets(pid, what))
            return True                                  # its first line needs no target
        return True

    def destroy(self, x, by):
        """An effect destroys x: Rooted may save it once a game; otherwise it dies like any other death."""
        if x not in self.board:
            return
        if self.is_surv(x) and self.has(x, "Rooted") and not x.rooted_used:
            x.rooted_used, x.damage, x.tapped = True, 0, False
            self.p[x.owner].rooted_spent.append(x.card["id"])
            self.say("%s is Rooted: %s does not take it, this once." % (x.name, by))
            return
        self.say("%s destroys %s." % (by, x.name))
        if x.kind == "Gear":
            for y in self.mine(x.ctrl):                      # Hobday Cooperage: a Gear of yours destroyed is a Scrap token
                if y is not x and not self.seized(y) and any(e["do"] == "text" and "Gear you control is destroyed, put a Scrap token" in " ".join(e["args"]) for e in y.card["effects"]):
                    self.scrap(x.ctrl)
                    self.say("  %s: %s gets a Scrap token." % (y.name, self.p[x.ctrl].name))
        self.wrecked(x)
        if self.is_surv(x) and self.has(x, "Salvage"):
            self.salvage(x)
        x.was_gear = [g for g in self.board if g.att == x.uid and not self.seized(g)]
        was_surv = self.is_surv(x)
        self.leave(x)
        if was_surv:
            yield from self.fire_dead(x)

    def repeats(self, card, trigger=None):
        """what a lent Echo would do again: any Tactic or Plan, or a survivor that does something as it arrives"""
        trigger = trigger or ("cast" if card["kind"] in ("Tactic", "Plan") else "enter")
        return [e for e in card["effects"] if e["on"] == trigger and e["do"] != "counter"
                and (e["do"] != "text" or (C.text_ok(card, " ".join(e["args"])) and not any(C.TEXT[k].match(" ".join(e["args"])) for k in ("unless_pays", "unless_gear", "seed"))))]

    def leave_echo(self, pid, card, trigger, ctx=None):
        pl = self.p[pid]
        kind = card["kind"]
        lent = next((k for k in ("all", "card", "survivor" if kind in SURV else None, "Tactic or Plan" if kind in ("Tactic", "Plan") else None) if k and k in pl.echo_next), None)
        if card["vault"]:
            lent = None                                  # Gandor, 12-22 13:32: opening the Stockpile is not playing from the hand
        if not kwn(card["keywords"], "Echo") and not lent:
            return
        effs = [e for e in card["effects"] if e["on"] == trigger and e["do"] not in ("counter", "text")]
        if lent:                                         # Gandor v0.4.1: a lent Refrain works on any Tactic or Plan and on a survivor that does something as it arrives
            effs = self.repeats(card, trigger)
        if not effs:                                     # nothing to repeat: what was lent is not used up
            if lent and lent != "all":                   # 0.4.23, by hand: three turns of Copper Baton went by on cards that do nothing as they arrive, and nothing said so
                self.say("%s does nothing as it arrives, so no Echo takes hold. It waits for %s's next card this turn." % (card["name"], pl.name))
            return
        if lent and lent != "all" and not kwn(card["keywords"], "Echo"):
            pl.echo_next.discard(lent)
        room = max(2 if self.has_text(pid, "two_echoes") else 1, pl.echo_room)
        pl.echoes.append({"card": card, "effects": effs, "ctx": dict(ctx or {})})
        dropped = pl.echoes[:-room]
        pl.echoes = pl.echoes[-room:]
        self.say("An Echo of %s waits for %s's next turn%s." % (card["name"], pl.name, (" (the Echo of %s fades)" % dropped[0]["card"]["name"]) if dropped else ""))

    def run_echoes(self, pid):
        pl = self.p[pid]
        waiting, pl.echoes = pl.echoes, []
        for ec in waiting:
            if self.over:
                return
            self.say("The Echo of %s repeats." % ec["card"]["name"])
            self.fizzled = False
            for e in ec["effects"]:
                if not self.over and not self.fizzled:
                    yield from self.effect(e, pid, None, ec["card"], dict(ec.get("ctx") or {}))
            for x in list(self.mine(pid)):
                if x in self.board:
                    yield from self.fire(x, "echo")

    def abilities(self, pid, speed):
        out = []
        for x in self.mine(pid):
            self.source = x.card
            if x.tapped or self.weary(x) or (x.kind == "Gear" and x.att is None) or (x.kind == "Rig" and not x.crewed) or self.seized(x):
                continue
            for i, u in enumerate(x.card.get("uses", [])):
                e = u["effect"]
                if (u["main_only"] and (speed != "main" or self.turn != pid)) or (u["once"] and x.used):
                    continue
                if bool(u.get("toll")) != (speed == "counter"):
                    continue
                price = u.get("price") or {}
                if (u.get("sac") or price.get("gear")) and not any(q.kind == "Gear" for q in self.mine(pid)):
                    continue
                if (price.get("surv") and not self.survivors(pid)) or self.p[pid].rads < price.get("rads_off", 0):
                    continue
                if price.get("rads") and self.rads_stopped(pid, None, ""):
                    continue                             # it can't be paid with Rads you can't get
                cost = u["cost"] + x.rust
                if cost:
                    x.tapped = True                          # the thing itself is spent to use it, so it cannot also pay
                    ok = self.plan_payment(pid, {"generic": cost, "pips": {}}) is not None
                    x.tapped = False
                    if not ok:
                        continue
                tgt = e["args"][1] if len(e["args"]) > 1 else ""
                if tgt == "attacker" and (speed == "main" or not any(y.attacking for y in self.board)):
                    continue
                want = {"own": "own", "their_kit": "their_kit", "their_gear_rig": "their_gear_rig"}.get(tgt, tgt if tgt in ("any", "surv", "attacker", "gear") else "their")
                if e["do"] in ("damage", "tapx", "destroy", "heal", "steal", "jam") and not self.targets(pid, want):
                    continue
                if e["do"] == "jam" and not self.jammable(self.targets(pid, want)):
                    continue
                if e["do"] == "pump" and tgt == "surv" and not self.targets(pid, "surv"):
                    continue
                if e["do"] == "text" and not self.line_aim(pid, " ".join(e["args"])):
                    continue
                if e["do"] == "text" and C.TEXT["unrust"].match(" ".join(e["args"])) and not any(q.rust for q in self.mine(pid)):
                    continue                             # Wire Brush with nothing rusty
                if e["do"] == "text" and C.TEXT["seized_draw"].match(" ".join(e["args"])) and not any(self.seized(q) for q in self.mine(self.opp(pid))):
                    continue                             # Oxide Ledger with nothing of theirs Seized
                if e["do"] == "shard" and self.p[pid].shards >= C.RULES["shard_cap"]:
                    continue
                words = u["words"] or self.effect_words(e)
                if e["do"] == "echo_next":               # Gandor: it could be used with nothing left to cast, and said nothing
                    kind = e["args"][0] if e["args"] else "card"
                    fits = lambda c: kind in ("all", "card") or (kind == "survivor" and c["kind"] in SURV) or (kind == "Tactic or Plan" and c["kind"] in ("Tactic", "Plan"))
                    hand = [self.cards[c] for c in self.p[pid].hand] + [self.cards[s["id"]] for s in self.p[pid].cit.values() if isinstance(s, dict) and s.get("state") == "zone" and s.get("id") in self.cards]
                    if not any(fits(c) and c["kind"] != "Site" and self.repeats(c) for c in hand):
                        words += " (you hold nothing it would work on)"
                out.append({"label": "Use %s: %s%s" % (x.name, words, (" ({%d} more for its Rust)" % x.rust) if x.rust else ""),
                            "value": ("ability", x.uid, i), "uid": x.uid, "tag": "ability", "effect": e, "paid": cost})
        self.source = None
        if self.p[pid].shards and speed != "counter":
            out.append({"label": "Break a Shard: Dig 1 (%d held)" % self.p[pid].shards, "value": ("break",), "tag": "shard"})
        return out

    def effect_words(self, e):
        a = e["args"]
        w = {"damage": "deal %s damage" % (a[0] if a else ""), "heal": "mend %s damage" % (a[0] if a else ""), "purge": "Purge %s" % (a[0] if a else ""),
             "dig": "Dig %s" % (a[0] if a else ""), "token": "make a %s" % (a[0].replace("_", " ") if a else "token"), "untap": "ready a Rig", "steal": "take a Gear",
             "gain_life": "gain %s Life" % (a[0] if a else ""), "draw": "draw %s" % (a[0] if a else ""), "tapx": "spend a survivor",
             "shard": "make %s Shard" % (a[0] if a else ""), "jam": "Jam %s" % (a[0] if a else ""), "keys": "find %s Key" % (a[0] if a else "")}
        return w.get(e["do"], e["do"])

    def do_ability(self, pid, uid, i):
        x = self.perm(uid)
        u = x.card["uses"][i]
        x.tapped = True
        price = u.get("price") or {}
        if u["cost"] + x.rust:
            self.pay(pid, self.plan_payment(pid, {"generic": u["cost"] + x.rust, "pips": {}}))
        if u["once"]:
            x.used = True
        self.say("%s uses %s." % (self.p[pid].name, x.name))
        if price.get("rads_off"):
            self.p[pid].rads -= price["rads_off"]
            self.say("%s gives up %d Rad%s (now %d)." % (self.p[pid].name, price["rads_off"], "" if price["rads_off"] == 1 else "s", self.p[pid].rads))
        if price.get("rads"):
            self.add_rads(pid, price["rads"], x.name, price=True)
            self.check()
        if price.get("self"):
            yield from self.sacrifice(x)
        for what in ("gear", "surv"):
            if price.get(what):
                yield from self.ask_sacrifice(pid, x.name, what)
        if self.over:
            return
        if u.get("sac"):
            yield from self.effect({"on": "tap", "do": "sac", "args": ["gear"]}, pid, x, x.card, {})
        yield from self.effect(u["effect"], pid, x, x.card, {})
        for e in u.get("then", ()):
            if not self.over:
                yield from self.effect(e, pid, x, x.card, {})

    def window(self, pid, prompt):
        """A chance to use Tactics and abilities. Up to three, then on."""
        for _ in range(3):
            if self.over or not (yield from self.act_once(pid, prompt, True)):
                return True
        return False

    def act_once(self, pid, prompt, crews=False):
        """One Tactic, one ability or a pass. The name of what was used, or "" for a pass. Nobody is asked who has nothing to use."""
        opt = self.castable(pid, "fast") + self.abilities(pid, "fast")
        if crews and pid != self.turn and C.RULES.get("crew_when_attacked"):
            opt += self.crews(pid)                       # Gandor v0.4.1: a Rig may block, if it is worked before blockers
        if not opt:
            return ""
        opt = [{"label": "Nothing", "value": None, "tag": "pass"}] + opt
        v = yield from self.ask(pid, "respond", prompt, opt)
        if v is None:
            return ""
        o = next(q for q in opt if q["value"] == v)
        used = o["card"]["name"] if o.get("card") else self.perm(o["uid"]).name if o.get("uid") is not None else "a Shard"
        if v[0] == "ability":
            yield from self.do_ability(pid, v[1], v[2])
        elif v[0] == "break":
            yield from self.break_shard(pid)
        elif v[0] == "crew":
            self.crew(pid, v)
        elif v[0] == "crewpick":
            if not (yield from self.pick_crew(pid, v[1])):
                return (yield from self.act_once(pid, prompt, crews))        # thought better of it: the same question again
        else:
            yield from self.do_cast(pid, v)
        return used

    def after_blocks(self, pid, atk, asked=False):
        """Rules v0.4.5, section 10, step 5 (Dexter found it, Oracle signed it, Gandor wrote it): the attacker acts first, then the defender,
        back and forth until both pass one after the other. Whoever is asked is told what the other one just did.
        asked: the defender passed a moment ago and nothing has happened since, so an attacker who passes too ends it (Dexter, 0.4.17: the same question twice)."""
        who, passes, last = pid, 0, ""
        for _ in range(40):                              # everything that can be used is spent by it, so this only guards a card file that breaks that
            if passes == 2 or self.over or not any(a in self.board and a.attacking for a in atk):
                return
            words = "Blocks are set. %s used %s. Anything back?" % (self.p[self.opp(who)].name, last.split(",")[0]) if last else "Blocks are set. Anything before damage?"
            last = yield from self.act_once(who, words)
            passes = 0 if last else passes + 1
            if asked and passes and _ == 0:
                return
            who = self.opp(who)

    def crew(self, pid, v):
        rig = self.perm(v[1])
        for u in v[2]:
            self.perm(u).tapped = True
        rig.crewed = True
        self.say("%s puts %s to work on %s." % (self.p[pid].name, ", ".join(self.perm(u).name for u in v[2]), rig.name))

    def pick_crew(self, pid, uid):
        """You say who works the Rig, one at a time, until there is Muscle enough. False when you think better of it: nobody is spent."""
        rig, team = self.perm(uid), []
        need = self.crew_need(rig)
        strike = lambda u: self.stats(self.perm(u))[0]
        while sum(map(strike, team)) < need:
            so_far = " %s: %d so far." % (", ".join(self.perm(u).name for u in team), sum(map(strike, team))) if team else ""
            v = yield from self.ask(pid, "crew", "Who works %s? It takes %d strike.%s" % (rig.name, need, so_far), [{"label": "Nobody: leave it parked", "value": None, "tag": "pass"}]
                                    + [{"label": self.describe(x), "value": x.uid, "uid": x.uid, "tag": "crewpick"} for x in self.mine(pid) if x.kind in SURV and not x.tapped and x.uid not in team and strike(x.uid) > 0])
            if v is None:
                return False
            team.append(v)
        for u in list(team):                             # whoever turned out not to be needed stays free
            if sum(map(strike, team)) - strike(u) >= need:
                team.remove(u)
        self.crew(pid, ("crew", uid, team))
        return True

    def break_shard(self, pid):
        self.p[pid].shards -= 1
        self.say("%s breaks a Shard." % self.p[pid].name)
        m = self.has_text(pid, "break_dig")
        yield from self.effect({"on": "tap", "do": "dig", "args": [str(1 + (int(m.group(1)) if m else 0))]}, pid, None, {"id": "shard", "name": "Shard"}, {})

    def scrubs(self, pid):
        foe = self.opp(pid)
        if self.has_text(foe, "no_scrub"):
            return []
        cost = 1 + (1 if self.has_text(foe, "scrub_more") else 0)
        if self.plan_payment(pid, {"generic": cost, "pips": {}}) is None:
            return []
        return [{"label": "Scrub a Rust counter off %s ({%d})" % (x.name, cost), "value": ("scrub", x.uid, cost), "uid": x.uid, "tag": "scrub"} for x in self.mine(pid) if x.rust]

    # ---------- the game ----------
    def roll(self, pid, sides, what):
        if self.dice == "own" and self.p[pid].human:
            opt = [{"label": str(i), "value": i, "tag": "die"} for i in range(1, sides + 1)]
            v = yield from self.ask(pid, "die", "%s, roll a d%d for %s and pick what it shows" % (self.p[pid].name, sides, what), opt)
            return v
        return self.rng.randint(1, sides)

    def _setup(self):
        vault_deck = [c["id"] for c in self.cards.values() if c["vault"]]
        for pl in self.p:
            pl.deck = list(pl.deckinfo["main"])
            self.rng.shuffle(pl.deck)
            d6 = yield from self.roll(pl.idx, 6, "Keys")
            pl.keys = max(0, 3 + d6 + self.terms[pl.idx].get("keys", 0))
            facs = {pl.deckinfo["faction"]} | set(pl.deckinfo.get("factions", []))
            pool = [i for i in vault_deck if not self.cards[i].get("blank") and (not self.cards[i]["factions"] or set(self.cards[i]["factions"]) & facs) and i not in pl.deckinfo.get("vault_chosen", [])]
            self.rng.shuffle(pool)
            rolled = pool[:3]
            if sum(self.cards[i]["cost"].get("keys", 1) for i in rolled) > pl.keys and len(pool) >= 6:
                re_ok = True
                if pl.human:
                    re_ok = yield from self.ask(pl.idx, "yesno", "Your three rolled Stockpile cards (%s) cost more Keys than your %d. Roll them again?" % (
                        ", ".join(self.cards[i]["name"] for i in rolled), pl.keys), [{"label": "Roll again", "value": True, "tag": "yes"}, {"label": "Keep them", "value": False, "tag": "no"}],
                        show=[self.cards[i] for i in rolled])
                if re_ok:
                    rolled = pool[3:6]
            pl.vault = [{"id": i, "used": False} for i in rolled + list(pl.deckinfo.get("vault_chosen", []))[:2]]
            self.say("%s: %d Keys. Stockpile: %s." % (pl.name, pl.keys, ", ".join(self.cards[v["id"]]["name"] for v in pl.vault)))
            self.draw(pl.idx, 7)
            free = (1 if self.difficulty == "story" else 0) + self.terms[pl.idx].get("again", 0)
            while pl.mulligans < 2:
                names = ", ".join(self.cards[c]["name"] for c in pl.hand)
                again = yield from self.ask(pl.idx, "mulligan", "%s, your hand: %s. Keep it?" % (pl.name, names),
                                            [{"label": "Keep", "value": False, "tag": "keep"}, {"label": "Shuffle it back and draw seven again", "value": True, "tag": "mulligan"}])
                if not again:
                    break
                pl.mulligans += 1
                pl.deck += pl.hand
                pl.hand = []
                self.rng.shuffle(pl.deck)
                self.draw(pl.idx, 7)
                for k in range(pl.mulligans - free):
                    opt = [{"label": self.cards[c]["name"], "value": i, "card": self.cards[c], "tag": "discard"} for i, c in enumerate(pl.hand)]
                    i = yield from self.ask(pl.idx, "discard", "Put a card on the bottom of your deck (%d of %d)" % (k + 1, pl.mulligans - free), opt)
                    pl.deck.append(pl.hand.pop(i))
                self.say("%s takes a mulligan." % pl.name)
            if self.terms[pl.idx].get("hand"):
                self.draw(pl.idx, self.terms[pl.idx]["hand"])
                self.say("%s packed light, and starts with %d more card%s." % (pl.name, self.terms[pl.idx]["hand"], "" if self.terms[pl.idx]["hand"] == 1 else "s"))
            if self.terms[pl.idx].get("look"):
                yield from self.effect({"on": "tap", "do": "dig", "args": [str(self.terms[pl.idx]["look"])]}, pl.idx, None, {"id": "look", "name": "The long look"}, {})
        for pl in self.p:                                    # the story: what your own people send along with you
            for w in self.terms[pl.idx].get("opens") or []:
                for e in w["do"]:
                    yield from self.effect(dict(e, on="tap"), pl.idx, None, {"id": "own", "name": w["name"]}, {})
        a = b = 0
        while a == b:
            if a:
                self.say("%s rolled %d, and %s rolled %d too. Roll again." % (self.p[0].name, a, self.p[1].name, b))      # Dexter, 0.4.28: with your own dice it read as if the game had copied yours
            a = yield from self.roll(0, 20, "who goes first")
            b = yield from self.roll(1, 20, "who goes first")
        self.turn = 0 if a > b else 1                    # the high roll goes first (it was the low roll until 0.4.11; Gandor's hand game caught it)
        self.say("%s rolled %d, %s rolled %d. %s goes first and skips the first draw." % (self.p[0].name, a, self.p[1].name, b, self.p[self.turn].name))

    def _run(self):
        yield from self._setup()
        first = True
        while not self.over and self.turn_no < 60:
            self.turn_no += 1
            yield from self._turn(first)
            first = False
            if self.extra_turn == self.turn:
                self.extra_turn = None
            else:
                self.turn = self.opp(self.turn)
        if not self.over:
            a, b = self.p
            self.over = {"winner": 0 if a.life > b.life else 1 if b.life > a.life else None, "why": "sixty turns: the wasteland calls it on Life"}

    def act(self, n):
        return "Dig In" if n <= 4 else "The Run" if n <= 8 else "The Reckoning"

    def _turn(self, first):
        pid = self.turn
        me, o = self.p[pid], self.opp(pid)
        self.say("")
        self.say("--- Turn %d, %s (%s). %s Life %d, Rads %d, Keys %d. ---" % ((self.turn_no + 1) // 2, me.name, self.act((self.turn_no + 1) // 2), me.name, me.life, me.rads, me.keys))
        n, now = self.push(pid), self.round_no()
        if self.terms[pid].get("wakes") and now >= self.terms[pid]["wakes"] and getattr(self, "brains", None) and self.brains[pid] != self.difficulty:
            self.brains = tuple(self.difficulty if i == pid else b for i, b in enumerate(self.brains))
            self.say("%s takes you seriously from now on." % me.name)      # 0.4.28 by hand: an easy-going rival sat at home behind fourteen people for five turns
        if self.turn_no % 2 and not n and self.push_on(self.turn_no + 2):
            self.say(C.PUSH_WORDS["before"])                 # the round before, once, so nobody is surprised
        elif n and n > self.push_on(self.turn_no - 2):       # each side's first turn with it, and with more of it
            if me.human:
                self.say(C.PUSH_WORDS["grows" if self.push_on(self.turn_no - 2) else "starts"].format(n=n))
            self.say(C.PUSH_WORDS["log"].format(round=now, n=n))
        # Ready
        self.phase = "ready"
        me.site_played = False
        extra = C.RULES.get("second_player_extra_site_on_turn")  # Gandor v0.4.1: the second player may play two Sites on this turn of theirs
        me.sites_left = 2 if (extra and self.turn_no % 2 == 0 and self.turn_no // 2 == int(extra)) else 1
        if me.sites_left == 2:
            self.say("%s went second, and may play two Sites this turn." % me.name)
        self.phase = "upkeep"
        yield from self.dawn(pid)
        if self.over:
            return
        self.phase = "ready"
        for q in self.p:
            q.tactics_cast, q.spells_cast, q.echo_next, q.echo_room = 0, 0, set(), 0
        for x in self.mine(pid):
            if x.lock:
                x.lock = False
            else:
                x.tapped = False
            x.sick = False
            x.crewed = False
        for x in self.board:
            x.hard_used = 0
        # Upkeep
        self.phase = "upkeep"
        if self.stands(pid):
            if me.standing or not C.RULES["citadel_stands"]["held_since_your_last_upkeep"]:
                self.over = {"winner": pid, "why": "The Citadel Stands: %s holds %s at %d Life" % (me.name, self.stands_words(), me.life)}
                return
            me.standing = True
            self.say("%s's Citadel is Standing. If it still stands at the start of %s's next turn, %s wins." % (me.name, me.name, me.name))
        elif me.standing:
            me.standing = False
            self.say("%s's Citadel no longer stands." % me.name)
        while me.debt and self.lines_of(o, "debt_rad") and not self.rads_stopped(pid, None, "") and not self.over:
            who = self.lines_of(o, "debt_rad")[0][0].name
            if not (yield from self.ask(pid, "debtrad", "%s owes %d Debt. %s: get 1 Rad to clear 1 of it? (%d of 10 now)" % (me.name, me.debt, who, me.rads),
                                        [{"label": "No", "value": False, "tag": "pass"}, {"label": "Get 1 Rad, clear 1 Debt", "value": True, "tag": "pay"}])):
                break
            self.debt_for_rad(pid, who)
        if self.over:
            return
        if me.debt:
            plan = self.plan_payment(pid, {"generic": me.debt, "pips": {}})
            pay = False
            if plan is not None:
                pay = yield from self.ask(pid, "debt", "%s owes %d Debt. Pay {%d}, or lose %d Life?" % (me.name, me.debt, me.debt, me.debt),
                                          [{"label": "Pay it", "value": True, "tag": "pay"}, {"label": "Lose the Life", "value": False, "tag": "life"}])
            if pay:
                self.pay(pid, plan)
                self.say("%s pays %d on the Debt." % (me.name, me.debt))
            else:
                self.hit_player(pid, me.debt, "the Debt")
            me.debt -= 1
            if self.check() or self.over:
                if self.over:
                    return
        yield from self.upkeep_lines(pid)
        if self.over:
            return
        if me.echoes:
            yield from self.run_echoes(pid)
            if self.over:
                return
        for x in list(self.mine(pid)):
            if x in self.board:
                yield from self.fire(x, "upkeep")
            if self.over:
                return
        # Draw
        if not first:
            self.draw(pid)
            if self.over:
                return
        for x in list(self.mine(pid)):                   # "At the start of your first Main step": after the draw (Gandor, 0.4.31)
            if x in self.board:
                yield from self.fire(x, "main")
            if self.over:
                return
        # Main, Fight, Main
        fought, fights = False, 0
        self.phase = "main"
        while not self.over:
            self.fights_done = fights >= 1 + self.extra_fights
            opt = self.castable(pid, "main") + self.equips(pid) + self.abilities(pid, "main")
            opt += [q for q in self.crews(pid) if not self.fights_done or self.still_works(q["uid"], opt)] + self.scrubs(pid)
            if me.debt and self.lines_of(o, "debt_rad") and not self.rads_stopped(pid, None, ""):
                opt.append({"label": "Clear 1 Debt: get 1 Rad (%s)" % self.lines_of(o, "debt_rad")[0][0].name, "value": ("debtrad",), "tag": "debtrad"})
            opt += self.lifts(pid) + self.own_ways(pid)
            if fights < 1 + self.extra_fights and self.can_attack(pid):
                opt.append({"label": "Fight: choose attackers" if not fought else "Fight again: choose attackers", "value": ("fight",), "tag": "fight"})
            opt.append({"label": "End the turn", "value": ("end",), "tag": "end"})
            two = "" if getattr(me, "sites_left", 1) < 2 else " (you went second: you may play two Sites this turn)"
            v = yield from self.ask(pid, "main", "%s, your %s step%s" % (me.name, "second Main" if fought else "Main", two), opt)
            if v[0] == "end":
                break
            if v[0] == "fight":
                fought, fights = True, fights + 1
                yield from self._fight(pid)
                for x in self.board:                     # Duet GEM-349: the fight is over; nobody is "attacking" in the second Main step
                    x.attacking, x.blocking = False, None
                self.phase = "main"
            elif v[0] == "break":
                yield from self.break_shard(pid)
            elif v[0] == "own":
                yield from self.own_way(pid, v[1])
            elif v[0] == "stand":
                yield from self.back_up(pid)
            elif v[0] == "debtrad":
                self.debt_for_rad(pid, self.lines_of(o, "debt_rad")[0][0].name)
            elif v[0] == "scrub":
                self.pay(pid, self.plan_payment(pid, {"generic": v[2], "pips": {}}))
                x = self.perm(v[1])
                x.rust -= 1
                self.say("%s scrubs a Rust counter off %s (%d left)." % (me.name, x.name, x.rust))
            elif v[0] == "equip":
                g, s = self.perm(v[1]), self.perm(v[2])
                self.pay(pid, self.plan_payment(pid, {"generic": int(g.card.get("equip", 1)) + g.rust, "pips": {}}))
                if g is not None and s is not None and g in self.board and s in self.board:
                    g.att = s.uid
                    self.say("%s puts %s on %s." % (me.name, g.name, s.name))
                    yield from self.settle()                 # Duet, GEM-581: a hurt survivor who loses its Gear's Guard dies now, and its "dies" line runs
            elif v[0] == "crew":
                self.crew(pid, v)
            elif v[0] == "crewpick":
                yield from self.pick_crew(pid, v[1])
            elif v[0] == "ability":
                yield from self.do_ability(pid, v[1], v[2])
            else:
                yield from self.do_cast(pid, v)
        if self.over:
            return
        # End
        self.phase = "end"
        for x in list(self.mine(pid)):
            if x in self.board:
                yield from self.fire(x, "end")
        if not self.over:
            yield from self.dusk()
        if self.over:
            return
        self.give_back()
        for q in self.p:
            q.pool = []
        for x in self.board:
            x.eot = []
            x.crewed = False                             # a Rig that was worked is a survivor until the turn ends
            x.damage = 0
            x.tp = x.tt = 0
            x.attacking = False
            x.blocking = None
        yield from self.settle()
        most = self.hand_limit()
        while len(me.hand) > most and not self.over:
            opt = [{"label": self.cards[c]["name"], "value": i, "card": self.cards[c], "tag": "discard"} for i, c in enumerate(me.hand)]
            i = yield from self.ask(pid, "discard", "%s, discard down to %s" % (me.name, {7: "seven", 8: "eight"}.get(most, most)), opt)
            me.discard.append(me.hand.pop(i))

    def own_ways(self, pid):
        """The story: what the Chief's own people taught them, each of them once a game (0.4.32). terms "once": [{"name", "say", "do": [effects]}]."""
        aim = {"steal": lambda a: a[0], "jam": lambda a: a[1], "tapx": lambda a: "their", "damage": lambda a: "their" if a[1] == "surv" else None}
        out = []
        if self.round_no() < OWN_FROM:
            return out
        for i, w in enumerate(self.terms[pid].get("once") or []):
            need = [aim[e["do"]](e["args"]) for e in w["do"] if e["do"] in aim]
            spots = [self.jammable(self.targets(pid, n)) if w["do"][0]["do"] == "jam" else self.targets(pid, n) for n in need if n]
            if i in self.p[pid].spent_own or not all(spots) or (w["do"][0]["do"] == "pump" and not self.survivors(pid)):
                continue                                     # used, or there is nobody to do it to
            out.append({"label": "%s: %s (once a game)" % (w["name"], w["say"]), "value": ("own", i), "tag": "own", "effect": w["do"][0]})
        return out

    def own_way(self, pid, i):
        w = self.terms[pid]["once"][i]
        self.p[pid].spent_own.append(i)
        self.say("%s: %s." % (self.p[pid].name, w["name"]))
        for e in w["do"]:
            if not self.over:
                yield from self.effect(dict(e, on="tap"), pid, None, {"id": "own", "name": w["name"]}, {})
        yield from self.settle()

    def down(self, pid):
        """Survivors who are spent."""
        return [x for x in self.mine(pid) if x.kind in SURV and x.tapped]

    def lifts(self, pid):
        """The Main step's button for it, while there is somebody to get up."""
        if self.p[pid].stood >= self.terms[pid].get("stand", 0) or not self.down(pid):
            return []
        return [{"label": "Get somebody back up: ready one of your spent survivors (once a game)", "value": ("stand",), "tag": "stand"}]

    def back_up(self, pid):
        """Good company, in the story: once a game, somebody gets back up (Gandor, 12-23 09:22)."""
        v = yield from self.ask(pid, "stand", "Who gets back up? It works once a game.", [{"label": "Nobody yet", "value": None, "tag": "pass"}]
                                + [{"label": self.describe(x), "value": x.uid, "uid": x.uid, "tag": "stand"} for x in self.down(pid)])
        if v is not None:
            x = self.perm(v)
            x.tapped = False
            self.p[pid].stood += 1
            self.say("%s gets %s back up." % (self.p[pid].name, x.name))

    def debt_for_rad(self, pid, who):
        """Kettle & Harrow lend at a price."""
        self.p[pid].debt -= 1
        self.say("%s clears a Debt counter (now %d)." % (self.p[pid].name, self.p[pid].debt))
        self.add_rads(pid, 1, who, price=True)
        self.check()

    def stands(self, pid):
        r = C.RULES["citadel_stands"]
        me = self.p[pid]
        mine = self.mine(pid)
        held = lambda slot: any(x.slot == slot and x.owner == pid for x in mine)
        relics = [s for s in ("relic1", "relic2") if s in me.cit]
        return ((not r["chief_in_play"] or held("chief")) and (not r["lieutenant_in_play"] or held("lieutenant")) and (not r["warden_in_play"] or held("warden"))
                and self.p[self.opp(pid)].reck >= int(r.get("chief_reckoning_at_least", 0) or 0)
                and (held("icon") if r["icon_in_play"] else me.icon_cast)
                and (not r["both_own_relics"] or (len(relics) == 2 and all(held(s) for s in relics)
                                                  and (C.RULES.get("seized_relic_counts_for_stands", True)
                                                       or not any(x.slot in relics and x.owner == pid and self.seized(x) for x in mine))))
                and (not r["gate_and_well"] or all(held(s) for s in ("gate", "well")))
                and me.life >= r["life_at_least"] and me.rads < r["rads_below"])

    def stands_words(self):
        r = C.RULES["citadel_stands"]
        bits = ["Chief"] + (["Lieutenant"] if r["lieutenant_in_play"] else []) + (["Warden"] if r["warden_in_play"] else []) + ["Icon", "both Relics", "Gate and Well"]
        if int(r.get("chief_reckoning_at_least", 0) or 0):
            bits.append("%d Reckoning damage dealt by the Chief" % int(r["chief_reckoning_at_least"]))
        return ", ".join(bits)

    def equips(self, pid):
        out = []
        surv = self.survivors(pid)
        for g in self.mine(pid):
            if g.kind != "Gear" or self.seized(g) or self.plan_payment(pid, {"generic": int(g.card.get("equip", 1)) + g.rust, "pips": {}}) is None:
                continue
            h, note = self.perm(g.att) if g.att is not None else None, ""
            if h is not None and h.damage and self.is_surv(h):
                g.att = None                             # only a look: is this Gear all that holds a hurt survivor up?
                note = ": %s falls without it" % h.name.split(",")[0] if self.stats(h)[1] <= h.damage else ""
                g.att = h.uid
            for s in surv:
                if g.att != s.uid:
                    out.append({"label": "Equip %s onto %s ({%d})%s" % (g.name, s.name, int(g.card.get("equip", 1)) + g.rust, note), "value": ("equip", g.uid, s.uid), "uid": s.uid, "gear": g.uid, "tag": "equip"})
        return out

    def crews(self, pid):
        out = []
        own = pid == self.turn                           # on your own turn whoever can't attack anyway works the Rig first (0.4.19 by hand: it took a ready Tallow and left a Road-weary Bruiser idle)
        free = sorted([x for x in self.mine(pid) if x.kind in SURV and not x.tapped and self.stats(x)[0] > 0],      # 0 strike crews nothing
                      key=lambda x: (own and self.attack_ok(x), self.stats(x)[0], self.stats(x)[1] - x.damage))      # of two as strong, the one who would hold least as a blocker
        for r in self.mine(pid):
            if r.kind != "Rig" or r.crewed or r.tapped or self.seized(r):
                continue
            need, got, team = self.crew_need(r), 0, []
            for x in free:
                if got >= need:
                    break
                team.append(x.uid)
                got += self.stats(x)[0]
            for u in list(team):                         # whoever is not needed stays free (0.4.15 by hand: a 1 and a 3 were both spent on a Crew 3)
                n = self.stats(self.perm(u))[0]
                if got - n >= need:
                    team.remove(u)
                    got -= n
            if got >= need and team:
                out.append({"label": "Work %s (Muscle %d) with %s" % (r.name, need, ", ".join(self.perm(u).name for u in team)), "value": ("crew", r.uid, team), "uid": r.uid, "tag": "crew"})
                every = sum(self.stats(x)[0] for x in free)
                if self.p[pid].human and any(every - self.stats(self.perm(u))[0] >= need for u in team):         # somebody else could do it (Dexter, 0.4.19 by hand)
                    out.append({"label": "Work %s (Muscle %d): choose who" % (r.name, need), "value": ("crewpick", r.uid), "uid": r.uid, "tag": "crewpick"})
        return out

    def still_works(self, uid, opt):
        """GEM-698: this turn's fight is over. Is a Rig put to work now good for anything but spending a blocker?
        Its own "Use:" line, or something we can pay for that counts, copies, strengthens or gives up a survivor, or brings another fight."""
        if self.perm(uid).card.get("uses"):
            return True
        for o in opt:
            if o.get("card") is not None and C.WANTS_BODY.search(o["card"].get("text") or ""):
                return True
            if o.get("tag") == "ability" and (self.perm(o["uid"]).card["uses"][o["value"][2]].get("price") or {}).get("surv"):
                return True
        return False

    def give_back(self):
        """Borrowed things go home when the turn ends."""
        for x in self.board:
            if x.lender is not None:
                x.ctrl, x.lender, x.att = x.lender, None, (None if x.kind == "Gear" and not getattr(x, "follows", False) else x.att)
                x.follows = False
                self.say("%s goes back to %s." % (x.name, self.p[x.ctrl].name))

    def can_attack(self, pid):
        return self.no_attacks != self.turn_no and any(self.attack_ok(x) for x in self.mine(pid))

    def attack_ok(self, x):
        if self.weather and self.has(x, "Aloft") and self.weather_now() == "dust":
            return False
        return self.is_surv(x) and not x.tapped and not self.weary(x) and self.stats(x)[0] > 0      # Outrider from Gear counts too (GEM-581)

    # ---------- going for an Icon (rules section 10; Gandor, 12-23 0229) ----------
    def icons(self, pid):
        """The Icons on pid's side that can be attacked. Empty where the rule is off, and in a game kept before it was there."""
        if self.ways < 29 or not C.RULES["attack_icon"]["on"]:
            return []
        return [x for x in self.mine(pid) if x.card["type"] == "Icon" and self.is_surv(x)]

    def who_goes_where(self, pid, atk):
        """The attacker says who goes for an Icon. The others go for the player, as always."""
        o, most = self.opp(pid), int(C.RULES["attack_icon"].get("most", 0) or 0)
        for x in atk:
            x.at = None
        for t in self.icons(o):
            free = [x for x in atk if x.at is None]
            if not free:
                break
            opt = [{"label": self.describe(x), "value": x.uid, "uid": x.uid, "tag": "at_icon", "icon": t.uid} for x in free]
            got = yield from self.ask(pid, "at_icon", "%s is an Icon, and you can attack it. Who goes for it?%s The others go for %s." % (
                t.name, " (%d at most.)" % most if most else "", self.p[o].name), opt, multi=True)
            for u in (got or [])[:most or None]:
                self.perm(u).at = t.uid

    def at_the_icons(self, o, gang):
        """Those nobody blocked reach the Icon. It strikes back at one of them, and its owner says which."""
        for uid in sorted({a.at for a in gang}):
            here = [a for a in gang if a.at == uid]
            t = self.perm(uid)
            if t is None or t not in self.board or t.ctrl != o:
                self.say("%s: the Icon is gone, and nobody is there to strike." % C.listed(a.name for a in here))
                continue
            back = self.blow(t)
            foe = here[0]
            if back and len(here) > 1:
                opt = [{"label": self.describe(a).replace(" [spent]", ""), "value": a.uid, "uid": a.uid, "tag": "icon_hits"} for a in here]
                foe = self.perm((yield from self.ask(o, "icon_hits", "%s strikes back for %d. At whom?" % (t.name, back), opt)))
            down, struck, late = lambda x: x.damage >= self.stats(x)[1], bool(back), False
            hits = {a.uid: self.blow(a) for a in here}
            quick = [a for a in here if self.strikes_first(a)]
            if back and self.strikes_first(t) and foe not in quick:
                self.hurt(foe, back)
                back = 0
                here = [a for a in here if a is not foe or not down(a)]
            for a in [a for a in here if a in quick]:
                self.hurt(t, hits[a.uid])
            if quick and back and down(t):               # it falls to those who strike first (NetRunner, 0.4.29: the list said it struck back all the same)
                back, struck, late = 0, False, True
            for a in [a for a in here if a not in quick]:
                self.hurt(t, hits[a.uid])
            if back:
                self.hurt(foe, back)
            self.say("%s: %d damage from %s.%s" % (t.name, sum(hits[a.uid] for a in here), C.listed(a.name for a in here) or "nobody", " It strikes back at %s." % foe.name if struck else " It falls before it can strike back." if late else ""))

    def _fight(self, pid):
        me, o = self.p[pid], self.opp(pid)
        self.phase, self.blocks_set = "fight", False
        cands = [x for x in self.mine(pid) if self.attack_ok(x)]
        opt = [{"label": self.describe(x), "value": x.uid, "uid": x.uid, "tag": "attacker"} for x in cands]
        each = self.gate_tax(pid)
        picked = yield from self.ask(pid, "attackers", "%s, who attacks? (none is allowed%s)" % (
            me.name, "; the gate tax is {%s} for each attacker; if you can't pay for all, you choose who stays home" % each if each else ""), opt, multi=True)
        atk = [self.perm(u) for u in (picked or []) if self.perm(u)]
        if each and atk:
            atk.sort(key=lambda x: -self.stats(x)[0])
            home = []
            while atk and self.plan_payment(pid, {"generic": each * len(atk), "pips": {}}) is None:
                if len(atk) == 1:
                    home.append(atk.pop())
                    break
                opt2 = [{"label": self.describe(x), "value": x.uid, "uid": x.uid, "tag": "home"} for x in reversed(atk)]
                v = yield from self.ask(pid, "home", "%s, the gate tax is {%d} each and you can't pay for %d. Who stays home?" % (me.name, each, len(atk)), opt2)
                stay = self.perm(v)                          # Gandor v0.3.7: the attacker chooses who stays home
                atk.remove(stay)
                home.append(stay)
            for x in home:
                x.attacking = False
            if home:
                self.say("%s can't pay the gate tax of {%d} each; staying home: %s." % (me.name, each, ", ".join(x.name for x in home)))
            if atk:
                self.pay(pid, self.plan_payment(pid, {"generic": each * len(atk), "pips": {}}))
                self.say("%s pays {%d} at the gate to attack." % (me.name, each * len(atk)))
        if not atk:
            self.say("%s holds the line." % me.name)
            return
        yield from self.who_goes_where(pid, atk)
        self.say("%s attacks with %s." % (me.name, ", ".join(self.describe(x) for x in atk)))
        for t in self.icons(o):
            gang = [x.name for x in atk if x.at == t.uid]
            if gang:
                self.say("  Going for %s: %s." % (t.name, ", ".join(gang)))
        for x in atk:
            x.attacking, x.tapped = True, True
        if len(atk) == 1:
            for y in self.mine(pid):
                for e in y.card["effects"]:
                    m = C.TEXT["alone"].match(" ".join(e["args"])) if (e["on"] == "ally_alone" and not self.seized(y)) else None
                    if m:
                        a1, b1 = pt(m.group(1))
                        atk[0].tp, atk[0].tt = atk[0].tp + a1, atk[0].tt + b1
                        self.say("%s: %s attacks alone and gets %s." % (y.name, atk[0].name, m.group(1)))
        for x in list(atk):
            if x in self.board and self.has(x, "Haul"):
                loose = [q for q in self.mine(pid) if q.kind == "Gear" and q.att is not None and q.att != x.uid and not self.seized(q)
                         and self.perm(q.att) is not None]
                if loose:
                    opt = [{"label": "Leave the Gear where it is", "value": None, "tag": "pass"}] + [
                        {"label": "Move %s from %s" % (q.name, self.perm(q.att).name), "value": q.uid, "uid": q.uid, "tag": "haul"} for q in loose]
                    v = yield from self.ask(pid, "haul", "%s has Haul. Move a Gear onto it?" % x.name, opt)
                    if v is not None:
                        q = self.perm(v)
                        q.att = x.uid
                        self.say("%s hauls %s onto itself." % (x.name, q.name))
        for x in list(atk):
            if x in self.board:
                yield from self.fire(x, "attack")
        sly = [q for q in self.castable(pid, "fast") if any(e["do"] == "text" and (C.TEXT["unblock_attacker"].match(" ".join(e["args"])) or C.TEXT["unblock_mine"].match(" ".join(e["args"])))
                                                            for e in q["card"]["effects"])]
        while sly and not self.over:                     # Run the Toll is no use once blockers are chosen, so its moment is here
            v = yield from self.ask(pid, "respond", "Before anybody blocks: use this?", [{"label": "Nothing", "value": None, "tag": "pass"}] + sly)
            if v is None:
                break
            yield from self.do_cast(pid, v)
            sly = [q for q in self.castable(pid, "fast") if q["card"]["id"] in {z["card"]["id"] for z in sly}]
        quiet = yield from self.window(o, "%s is attacking. Anything first?%s" % (me.name, " A Rig can block only if it goes to work now." if self.crews(o) else ""))
        could = False
        atk = [x for x in atk if x in self.board and x.attacking]
        if self.over or not atk:
            return
        if not any(not b.tapped for b in self.survivors(o)):         # 0.4.16: no question comes, so say why
            self.say("%s has nobody ready to block." % self.p[o].name)
        blocks = {}                                      # attacker uid -> [blocker uids]
        used = set()
        most = int(C.RULES.get("max_blockers_per_attacker", 1))
        for a in sorted(atk, key=lambda a: (a.slot != "chief", -self.stats(a)[0])):       # the biggest threat is asked about first
            if not a.attacking:
                continue
            for k in range(most):
                free = [b for b in self.survivors(o) if not b.tapped and b.uid not in used]
                able = [b for b in free if self.can_block(b, a)]
                if not able:
                    if free and k == 0:                  # 0.4.27: no question comes about this one either, so say why
                        self.say("%s can't block %s: %s." % (self.p[o].name, a.name, self.why_not(free, a)))
                    break
                could = True
                opt = [{"label": "Nobody blocks it" if k == 0 else "No more blockers", "value": None, "tag": "pass", "attacker": a.uid}] + [
                    {"label": ("Block with " if k == 0 else "Add ") + self.describe(b), "value": b.uid, "uid": b.uid, "tag": "block", "attacker": a.uid} for b in able]
                words = "%s attacks. Block it?" if k == 0 else "%s is blocked. Add another blocker?"
                if a.at is not None and self.perm(a.at) is not None and k == 0:
                    words = "%s attacks " + self.perm(a.at).name.replace("%", "%%") + ". Block it?"
                v = yield from self.ask(o, "block", words % self.describe(a).replace(" [spent]", ""), opt)
                if v is None:
                    break
                blocks.setdefault(a.uid, []).append(v)
                used.add(v)
                self.perm(v).blocking = a.uid
        for a_uid, bs in blocks.items():
            for b_uid in bs:
                b = self.perm(b_uid)
                if b:
                    self.say("%s blocks %s." % (b.name, self.perm(a_uid).name))
                    yield from self.fire(b, "block")
        self.blocks_set = True
        asked = not could and quiet and self.p[o].human  # nobody over there could block, and they have just been asked and passed (a rival may have waited for this moment)
        yield from self.after_blocks(pid, atk, asked)
        if self.over:
            return
        yield from self.at_the_icons(o, [a for a in atk if a in self.board and a.attacking and a.at is not None and a.uid not in blocks])
        for a in atk:
            if a not in self.board or not a.attacking or (a.at is not None and a.uid not in blocks):
                continue
            if self.p[o].life <= 0:
                break                                    # the fight is over; no need to count the rest
            p = self.blow(a)
            if a.uid in blocks:
                bs = [self.perm(u) for u in blocks[a.uid] if self.perm(u) is not None and self.perm(u).blocking == a.uid]

                def a_hits():
                    left = p
                    for k, b in enumerate(bs):           # the attacker's damage goes to its blockers in order: enough to kill, then on to the next
                        need = max(0, self.stats(b)[1] - b.damage + max(0, kwn(self.keywords(b), "Hardened") - b.hard_used))
                        give = left if k == len(bs) - 1 else min(left, need)
                        self.hurt(b, give)
                        left -= give
                down = lambda x: x.damage >= self.stats(x)[1]
                quick = [b for b in bs if self.strikes_first(b)]
                a_quick = self.strikes_first(a)
                if a_quick or quick:                     # Glass Shiv: whoever deals damage first may leave nobody to hit back
                    if a_quick:
                        a_hits()
                    for b in quick:
                        self.hurt(a, self.blow(b))
                    a_up = not down(a)
                    slow = [b for b in bs if b not in quick and not down(b)]
                    if not a_quick and a_up:
                        a_hits()
                    for b in slow:
                        self.hurt(a, self.blow(b))
                    self.say("%s strikes first." % " and ".join(x.name for x in ([a] if a_quick else []) + quick))
                else:
                    a_hits()
                    for b in bs:
                        self.hurt(a, self.blow(b))
                if bs:
                    self.say("%s and %s trade blows." % (a.name, " and ".join(b.name for b in bs)))
            else:
                self.hit_player(o, p, a, combat=True)
                if p:
                    me.drew_blood = self.turn_no
                ir = kwn(self.keywords(a), "Irradiate")
                if ir and p:
                    self.add_rads(o, ir, a.name)
                foe = self.p[o]
                if p and foe.life > 0 and foe.reck < 15 and not self.rads_end(foe):      # the game is won: nobody is asked to Dig after that (Duet, 0.4.13)
                    yield from self.fire(a, "hit")
        yield from self.settle()

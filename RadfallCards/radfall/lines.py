"""RADFALL: the Card Game - the card lines the table learned in 0.4.17 (GEM-691, Duet).

Game (engine.py) takes this class in. run_line does what a line says when it fires; the smaller questions below are read where they matter:
who may be aimed at, who can block whom, whose Rads are stopped, what a blow does, what is locked away and what comes back.
"""
import re

from . import cards as C

KIT = ("Gear", "Rig", "Outpost")
WEATHERS = [("still", "Still Air: nothing"), ("dust", "Dust: Aloft can't attack"), ("ash", "Ash-Fall: every survivor gets -1 strike"), ("acid", "Acid Rain: each player gets 1 Rad")]


class Named(Exception):
    """The target a card was just given, before the other side may answer it."""

    def __init__(self, value):
        super().__init__(value)
        self.value = value


def pair(s):
    a, b = s.split("/")
    return int(a), int(b)


class Lines:
    # ---------- reading the table ----------
    def lines_of(self, pid, key):
        """[(the card in play, the match)] for one of the plain-text lines, on what pid controls that is not Seized."""
        out = []
        for y in self.mine(pid):
            for e in y.card["effects"]:
                if e["do"] == "text":
                    m = C.TEXT[key].match(" ".join(e["args"]))
                    if m and not self.seized(y):
                        out.append((y, m))
        return out

    def own_line(self, x, key):
        """The match when x's own card, or a Gear it carries, says this."""
        for y in [x] + [g for g in self.board if g.att == x.uid and not self.seized(g)]:
            for e in y.card["effects"]:
                m = C.TEXT[key].match(" ".join(e["args"])) if e["do"] == "text" else None
                if m and (y is x or not (y.kind == "Gear" and y.att is None)):
                    return y, m
        return None

    def gate_tax(self, pid):
        """What pid pays for each attacker: every gate over there added together."""
        o = self.opp(pid)
        return (sum(int(m.group(1)) for k in ("attack_tax", "gate_tax2") for _, m in self.lines_of(o, k))
                + sum(int(m.group(1)) for y, m in self.lines_of(o, "gate_ready") if not y.tapped or self.ways < 26))      # Gandor, 12-23: her toll holds only while she is ready

    def can_block(self, b, a):
        """May b stand in front of a? The one place that knows: Aloft, no Rigs, no Spotters, nobody too big, or nobody at all."""
        if getattr(a, "unblockable", -1) == self.turn_no:
            return False
        if self.has(a, "Aloft") and not (self.has(b, "Aloft") or self.has(b, "Spotter")):
            return False
        for e in a.card["effects"]:
            if e["do"] != "text":
                continue
            t = " ".join(e["args"])
            if b.kind == "Rig" and C.TEXT["no_rig_block"].match(t):
                return False
            if C.TEXT["no_spotters"].match(t) and self.has(b, "Spotter"):
                return False
            m = C.TEXT["no_big_block"].match(t)
            if m and self.stats(b)[0] >= int(m.group(1)):
                return False
            if e["on"] == "attack" and not a.attacking and C.TEXT["unblocked_if_equipped"].match(t) and self.carries(a):
                return False                             # not on its way yet, but this is what will happen
        return True

    def why_not(self, bs, a):
        """0.4.27: why none of bs can stand in front of a, in a few words. The table used to say only that the blow landed."""
        if getattr(a, "unblockable", -1) == self.turn_no:
            return "it can't be blocked this turn"
        if self.has(a, "Aloft") and not any(self.has(b, "Aloft") or self.has(b, "Spotter") for b in bs):
            return "it is Aloft, so only a Spotter or somebody Aloft can"
        for e in a.card["effects"]:
            t = " ".join(e["args"]) if e["do"] == "text" else ""
            m = C.TEXT["no_big_block"].match(t)
            if m and all(self.stats(b)[0] >= int(m.group(1)) for b in bs):
                return "nobody with %s strike or more can" % m.group(1)
        return "its card says who can't"

    def carries(self, x):
        return any(g.att == x.uid and g.kind == "Gear" and not self.seized(g) for g in self.board)

    def walls(self, src, pid):
        """Wind-Wall: how much less an Aloft survivor's damage is to pid and pid's survivors."""
        if src is None or src.ctrl == pid or not self.is_surv(src) or not self.has(src, "Aloft"):
            return 0
        return sum(int(m.group(1)) for _, m in self.lines_of(pid, "wind_wall"))

    def blow(self, x):
        """The damage x deals across the table in a fight."""
        p = self.stats(x)[0]
        return max(0, p - self.walls(x, self.opp(x.ctrl))) if p else 0

    def charge(self, xs, later=False):
        """{uid: strike} if exactly these attack together: what they add to one another as they go is counted (Garrick's +1 for everybody).
        later: on their owner's next turn, when The Last Push may have begun or grown."""
        xs = list(xs)
        add = {x.uid: self.push_ahead(x.ctrl) if later else 0 for x in xs}
        for x in xs:
            for y in [x] + [g for g in self.board if g.att == x.uid and not self.seized(g)]:
                for e in y.card["effects"]:
                    a = e["args"]
                    if e["on"] == "attack" and e["do"] == "pump":
                        n = pair(a[0])[0]
                        for z in (xs if len(a) > 1 and a[1] == "all_own" else [x]):
                            add[z.uid] += n
                    elif e["do"] == "text":
                        t = " ".join(a)
                        if e["on"] == "attack" and C.TEXT["counter_self"].match(t) and y is x:
                            add[x.uid] += 1
                        m = C.TEXT["lead_buff"].match(t)
                        if m and y is not x and not x.attacking:
                            for z in xs:
                                add[z.uid] += pair(m.group(1))[0] if z is not x else 0
        if len(xs) == 1 and not xs[0].attacking:
            for y in self.mine(xs[0].ctrl):
                for e in y.card["effects"]:
                    m = C.TEXT["alone"].match(" ".join(e["args"])) if e["on"] == "ally_alone" and not self.seized(y) else None
                    if m:
                        add[xs[0].uid] += pair(m.group(1))[0]
        return {x.uid: max(0, self.stats(x)[0] + add[x.uid] - self.walls(x, self.opp(x.ctrl))) for x in xs}

    def hidden_from(self, x, pid, card):
        """Can pid's card not be aimed at x?"""
        if getattr(x, "hide", -1) == self.turn_no:
            return True
        return card is not None and card["kind"] == "Tactic" and x.ctrl != pid and self.own_line(x, "no_tactics") is not None

    def shield_of(self, x):
        """The Mirror Shield that will stop the next Tactic aimed at x, if it has not worked this turn."""
        return next((g for g in self.board if g.att == x.uid and not self.seized(g) and getattr(g, "shielded", -1) != self.turn_no
                     and any(e["do"] == "text" and C.TEXT["shield"].match(" ".join(e["args"])) for e in g.card["effects"])), None)

    def aim(self, pid, opt, prompt, e=None):
        """Ask for one of these targets. None when there is none, or when a Mirror Shield cancels the Tactic that asked."""
        for o in opt:
            o["effect"] = e
            x = self.perm(o["value"][1]) if o["value"][0] == "perm" else None
            if x is not None and self.by_tactic() and self.shield_of(x):
                o["label"] += ": its Mirror Shield will cancel this"
                o["shield"] = True
            elif x is not None and e and e["do"] in ("tapx", "bounce") and x.ctrl != pid and self.has(x, "Rooted"):
                o["label"] += ": Rooted, it will not be moved"
        if self.named is not None:                       # it was named when the card was played
            v, = self.named
            self.named = None
            if v is not None and v not in [o["value"] for o in opt]:
                self.say("%s finds nothing: what it was aimed at is gone." % self.source["name"])
                v = None
            if v is None:
                return None
        elif not opt:
            if self.naming:
                raise Named(None)
            return None
        else:
            v = yield from self.ask(pid, "target", prompt, opt)
        if self.naming:
            raise Named(v)
        if v and v[0] == "perm":
            x = self.perm(v[1])
            self.last_target, self.last_ctrl = x.uid, x.ctrl
            g = self.shield_of(x) if self.by_tactic() else None
            if g is not None:
                g.shielded, self.fizzled = self.turn_no, True
                self.say("%s's %s cancels %s." % (x.name, g.name, self.source["name"]))
                return None
        return v

    def by_tactic(self):
        return self.source is not None and self.source["kind"] == "Tactic"

    def barred(self, pid, card):
        """The Quarantined Psion: (whose doing, the least Rads, the least cost) when pid can't cast this now."""
        if card["kind"] != "Site" and not card["vault"]:
            for y, m in self.lines_of(self.opp(pid), "rad_bar"):
                if self.p[pid].rads >= int(m.group(1)) and C.mv(card) >= int(m.group(2)):
                    return y.name, int(m.group(1)), int(m.group(2))
        return None

    def top_card(self, viewer, q):
        """The top card of q's deck if viewer may see it now (Geiger Clicker, Lens Tower), or None."""
        pl = self.p[q]
        if not pl.deck:
            return None
        if self.lines_of(self.opp(q), "peek_theirs") or (viewer == q and any(y.att is not None for y, _ in self.lines_of(q, "peek_own"))):
            return self.cards[pl.deck[0]]
        return None

    def hand_limit(self):
        got = [int(m.group(1)) for q in (0, 1) for _, m in self.lines_of(q, "hand_size")]
        return max(got) if got else 7

    def weather_now(self):
        return self.weather if self.weather and any(self.lines_of(q, "weather") for q in (0, 1)) else None

    def rads_end(self, pl):
        """Do this player's Rads end the game?"""
        return pl.rads >= 10 and not self.lines_of(pl.idx, "cellar")

    def rads_less(self, pid):
        """[(the Gear worn, how many Rads it takes off each time)]"""
        return [(y, int(m.group(1))) for y, m in self.lines_of(pid, "rads_less") if y.att is not None]

    def rads_stopped(self, pid, src, on):
        """Why pid gets no Rads from this, or ''."""
        for y, _ in self.lines_of(pid, "no_rads_all"):
            if y.kind != "Gear" or y.att is not None:
                return y.name
        if src is not None and src.ctrl == pid and src in self.board:
            got = self.own_line(src, "no_rads_self") or (self.own_line(src, "no_rads_attacks") if on in ("attack", "hit") else None)
            if got:
                return got[0].name
        return ""

    # ---------- resources that wait for you ----------
    def loose(self, pid, n, fac):
        """n resources of this faction's kind (None: of any kind) wait for pid until the turn ends."""
        from .engine import Perm
        word = self.factions[fac]["resource"] if fac else "any resource"
        for _ in range(n):
            self.uids += 1
            x = Perm({"id": "loose", "name": word, "type": "Loose", "kind": "Loose", "vault": False, "factions": [], "keywords": [], "effects": [], "makes": [fac] if fac else [],
                      "any": fac is None, "text": ""}, pid, None, False, self.uids)
            x.loose = True
            self.p[pid].pool.append(x)

    def pool_words(self, pid):
        got = {}
        for x in self.p[pid].pool:
            got[x.name] = got.get(x.name, 0) + 1
        return ", ".join("%d %s" % (n, w) for w, n in got.items())

    def wanted(self, pid):
        """The factions whose resource pid could use: the deck's own first, then what the cards at hand cost."""
        me = self.p[pid]
        out = [me.deckinfo["faction"]] + list(me.deckinfo.get("factions", []))
        ids = list(me.hand) + [st["id"] for st in me.cit.values() if st["state"] == "zone"] + [cid for _, cid in me.auction]
        for cid in ids:
            out += list(self.cards[cid]["cost"].get("pips", {}))
        return [f for i, f in enumerate(out) if f in self.factions and f not in out[:i]]

    def add_loose(self, pid, n, what, name):
        me = self.p[pid]
        if what == "any":
            fs = self.wanted(pid)
            f = fs[0]
            if len(fs) > 1:
                f = yield from self.ask(pid, "resource", "%s: %d of which resource?" % (name, n), [{"label": self.factions[q]["resource"], "value": q, "tag": "resource"} for q in fs])
        else:
            f = next(q for q, v in self.factions.items() if v["resource"] == what)
        self.loose(pid, n, f)
        self.say("%s adds %d %s from %s. It waits until the turn ends." % (me.name, n, self.factions[f]["resource"], name))

    # ---------- giving up, locking away, coming back ----------
    def salvage(self, x):
        """x died with Salvage: a Scrap token, and Pinch grows."""
        self.scrap(x.ctrl)
        self.say("  Salvage: %s gets a Scrap token." % self.p[x.ctrl].name)
        for y, _ in self.lines_of(x.ctrl, "salvage_grow"):
            if y is not x:
                y.pp, y.pq = y.pp + 1, y.pq + 1
                self.say("  %s grows to %d/%d." % ((y.name,) + self.stats(y)))

    def wrecked(self, x):
        """A Gear or a Rig was destroyed: Dredge Yard across the table picks up the Scrap."""
        if x.kind in ("Gear", "Rig"):
            for y, _ in self.lines_of(self.opp(x.ctrl), "wreck_scrap"):
                self.scrap(y.ctrl)
                self.say("  %s: %s gets a Scrap token." % (y.name, self.p[y.ctrl].name))

    def sacrifice(self, x):
        """Its own player gives x up. A survivor dies of it, Rooted or not."""
        self.say("%s gives up %s." % (self.p[x.ctrl].name, x.name))
        if not self.is_surv(x):
            self.leave(x)
            return
        if self.has(x, "Salvage"):
            self.salvage(x)
        x.was_gear = [g for g in self.board if g.att == x.uid and not self.seized(g)]
        self.leave(x)
        yield from self.fire_dead(x)

    def ask_sacrifice(self, pid, name, kinds="surv"):
        xs = self.survivors(pid) if kinds == "surv" else [x for x in self.mine(pid) if x.kind == "Gear"]
        if not xs:
            return False
        opt = [{"label": self.describe(x) + (" (a Relic: lost for good)" if x.slot in ("relic1", "relic2") else ""), "value": x.uid, "uid": x.uid, "tag": "give"} for x in xs]
        v = yield from self.ask(pid, "give", "%s: give up which %s?" % (name, "survivor" if kinds == "surv" else "Gear"), opt)
        yield from self.sacrifice(self.perm(v))
        return True

    def lock_away(self, x, by=None, why=""):
        """x leaves the game. by: the card in play that holds it; it comes back when that card leaves."""
        if by is not None and x.ctrl != by.ctrl and self.has(x, "Rooted"):
            self.say("%s is Rooted and will not be moved." % x.name)
            return False
        slot, owner, back = x.slot, x.owner, not x.token and x.slot not in ("chief", "icon", "relic1", "relic2")
        self.say("%s locks %s away." % (why, x.name))
        self.leave(x, "exile")
        if back and by is not None:
            by.holds.append((owner, x.card["id"], slot))
        return back

    def put_in(self, cid, owner, ctrl=None, slot=None, tapped=False, why=""):
        """A card comes into play from somewhere other than a hand: its "enters play" lines run."""
        ctrl = owner if ctrl is None else ctrl
        card, own = self.cards[cid], self.p[owner]
        if card["type"] in ("Legend", "Icon") and any(y.card["id"] == cid for y in self.mine(ctrl)):
            own.discard.append(cid)
            self.say("There is a %s in play already: this one goes to the discard pile." % card["name"])
            return None
        if slot is None and ctrl == owner:               # your own Lieutenant or Warden is still your Lieutenant or Warden
            slot = next((s for s in ("lieutenant", "warden") if s in own.cit and own.cit[s]["id"] == cid and own.cit[s]["state"] == "play"), None)
        x = self.enter(card, owner, slot=slot)
        x.ctrl, x.tapped = ctrl, tapped or x.tapped
        self.say("%s%s comes back into play%s%s." % (why, card["name"], " spent" if tapped else "", "" if ctrl == owner else " for %s" % self.p[ctrl].name))
        yield from self.fire(x, "enter")
        return x

    def copy_in(self, card, pid, why):
        x = self.enter(card, pid, token=True)
        self.say("%s: a copy of %s comes into play." % (why, card["name"]))
        yield from self.fire(x, "enter")
        return x

    def settle(self):
        """The dead, what they set off, and whatever was locked away by a card that has left, until nothing is owed."""
        for _ in range(200):
            died = self.check()
            back, self.coming_back = self.coming_back, []
            if not died and not back:
                return
            for x in died:
                yield from self.fire_dead(x)
            for owner, cid, slot in back:
                if self.over:
                    return
                if cid in self.p[owner].exile:
                    self.p[owner].exile.remove(cid)
                    yield from self.put_in(cid, owner, slot=slot)

    # ---------- where a line can be aimed ----------
    def aims(self, pid, key, t=""):
        """The targets one of these lines could take now."""
        o = self.opp(pid)
        P = lambda q: self.perm(q["value"][1])
        if key == "rad_kill":
            return self.targets(pid, "surv")
        if key in ("unblock_mine", "one_outrider"):
            return self.targets(pid, "own")
        if key == "unblock_attacker":
            return [q for q in self.targets(pid, "attacker") if P(q).ctrl == pid]
        if key == "lock_attacker":
            return self.targets(pid, "attacker")
        if key == "lock_glowing":
            return [q for q in self.targets(pid, "surv") if self.has(P(q), "Irradiate") or self.has(P(q), "Glow")]
        if key == "lock_kit":
            return [q for q in self.targets(pid, "any_kit") if P(q).kind in ("Gear", "Outpost")]
        if key == "break_rusty":
            return [q for q in self.targets(pid, "any_kit") if P(q).rust and P(q).slot not in ("relic1", "relic2")]
        if key == "copy_gear":
            return [q for q in self.targets(pid, "own_kit") if P(q).kind == "Gear"]
        if key == "copy_surv":                           # a Legend is one of a kind: a copy could not stay
            return [q for q in self.targets(pid, "own") if P(q).card["type"] not in ("Legend", "Icon")]
        if key == "ready_rig":
            return [q for q in self.targets(pid, "rig") if P(q).tapped]
        if key == "rig_wakes":
            return [q for q in self.targets(pid, "rig") if not P(q).crewed and not P(q).tapped and not self.seized(P(q))]
        if key == "bring_back" or key == "top_deck":
            return [{"label": self.cards[c]["name"], "value": i, "card": self.cards[c], "tag": "take"} for i, c in enumerate(self.p[pid].discard)
                    if self.cards[c]["kind"] in C.SURV_TYPES]
        if key == "move_rust":
            frm = [q for q in self.targets(pid, "any_kit") if P(q).rust]
            return [q for q in frm if any(y is not P(q) for y in self.rust_room())]
        if key == "works_stop":
            return [y for y in self.mine(o) if y.kind in KIT]
        if key == "green_sky":
            return self.survivors(pid)
        return None

    def rust_room(self):
        return [y for y in self.board if y.kind in KIT and not self.seized(y)]

    def line_aim(self, pid, t):
        """False when a line needs something to work on and there is nothing."""
        key, _ = C.more_line(t)
        got = self.aims(pid, key, t) if key else None
        return got is None or bool(got)

    # ---------- what each line does ----------
    def run_line(self, k, m, e, pid, src, card, ctx):
        me, o = self.p[pid], self.opp(pid)
        foe, name = self.p[o], card["name"]
        if k == "rad_ward":
            me.rad_ward += 1
            self.say("%s: the next Rads %s would get this turn are stopped." % (name, me.name))
        elif k == "rad_grow":
            most = min(int(m.group(1)), me.rads)
            if most and src is not None and src in self.board:
                n = yield from self.ask(pid, "howmany", "%s: feed it how many of your %d Rads?" % (name, me.rads), [{"label": str(i), "value": i, "tag": "count"} for i in range(most + 1)])
                me.rads -= n
                src.pp, src.pq = src.pp + n, src.pq + n
                if n:
                    self.say("%s eats %d of %s's Rads and grows to %d/%d." % ((name, n, me.name) + self.stats(src)))
        elif k == "rad_seer":
            if me.deck:
                c0 = self.cards[me.deck[0]]
                can = not self.rads_stopped(pid, None, "")
                v = yield from self.ask(pid, "seer", "%s: the top card of your deck is %s. %s" % (name, c0["name"], "Get 1 Rad to take it?" if can else "You can't get Rads, so it stays."),
                                        ([{"label": "Get 1 Rad and take it (you have %d)" % me.rads, "value": True, "card": c0, "tag": "seer"}] if can else []) + [
                                            {"label": "Leave it there", "value": False, "tag": "pass"}], show=[c0])
                if v:
                    self.add_rads(pid, 1, name, price=True)
                    me.hand.append(me.deck.pop(0))
                    self.say("%s takes the top card." % me.name)
        elif k == "rad_kill":
            v = yield from self.aim(pid, self.aims(pid, k), "%s: destroy" % name, {"do": "destroy", "args": ["surv"]})
            if v:
                x = self.perm(v[1])
                n, who = self.stats(x)[0], x.ctrl
                yield from self.destroy(x, name)
                if x not in self.board:
                    self.add_rads(who, n, name)
        elif k == "overload":
            n = int(ctx.get("x", 0))
            for x in list(self.board):
                if self.is_surv(x):
                    self.hurt(x, n)
            self.say("%s deals %d to every survivor and every player." % (name, n))
            for q in (pid, o):
                self.hit_player(q, n, name)
            self.add_rads(pid, n, name)
        elif k == "green_sky":
            self.add_rads(o, len(self.survivors(pid)), name)
        elif k == "unblock_mine" or k == "unblock_attacker":
            v = yield from self.aim(pid, self.aims(pid, k), "%s: who can't be blocked?" % name, {"do": "unblock", "args": []})
            if v:
                x = self.perm(v[1])
                x.unblockable = self.turn_no
                if k == "unblock_mine":
                    x.hide = self.turn_no
                self.say("%s: %s can't be blocked%s this turn." % (name, x.name, " or targeted" if k == "unblock_mine" else ""))
        elif k == "no_spotters":
            if src is not None:
                self.say("%s can't be blocked by Spotters." % src.name)
        elif k == "all_outrider":
            for x in self.survivors(pid):
                x.eot = x.eot + ["Outrider"]
            self.say("%s: everybody on %s's side has Outrider until the turn ends." % (name, me.name))
        elif k == "one_outrider":
            v = yield from self.aim(pid, self.aims(pid, k), "%s: who gets Outrider and %s?" % (name, m.group(1)), {"do": "hurry", "args": [m.group(1)]})
            if v:
                x = self.perm(v[1])
                a, b = pair(m.group(1))
                x.eot, x.tp, x.tt = x.eot + ["Outrider"], x.tp + a, x.tt + b
                self.say("%s: %s has Outrider and gets %s until the turn ends." % (name, x.name, m.group(1)))
        elif k == "extra_fight":
            self.extra_fights += 1
            for x in self.survivors(pid):
                x.tapped = False
            self.say("%s: everybody on %s's side is ready, and there is one more Fight step this turn." % (name, me.name))
        elif k == "rig_wakes":
            v = yield from self.aim(pid, self.aims(pid, k), "%s: which Rig?" % name, {"do": "wake", "args": []})
            if v:
                r = self.perm(v[1])
                r.crewed = True
                self.say("%s gets %s going. Nobody has to work it." % (name, r.name))
        elif k == "ready_rig":
            v = yield from self.aim(pid, self.aims(pid, k), "%s: ready which Rig?" % name, {"do": "untap", "args": []})
            if v:
                self.perm(v[1]).tapped = False
                self.say("%s: %s is ready again." % (name, self.perm(v[1]).name))
        elif k == "add_any":                             # Fuel Cell Stack
            yield from self.add_loose(pid, C.NUMBER[m.group(1)], "any", name)
        elif k == "lock_small":
            for x in [x for x in self.survivors(o) if self.stats(x)[0] <= int(m.group(1))]:
                if src is not None and src in self.board:
                    self.lock_away(x, src, name)
        elif k == "lock_kit":
            v = yield from self.aim(pid, self.aims(pid, k), "%s: lock away" % name, {"do": "destroy", "args": ["kit"]})
            if v and src is not None and src in self.board:
                self.lock_away(self.perm(v[1]), src, name)
        elif k == "lock_attacker":
            v = yield from self.aim(pid, self.aims(pid, k), "%s: lock away which attacker?" % name, {"do": "tapx", "args": ["attacker"]})
            if v:
                x = self.perm(v[1])
                who, slot = x.owner, x.slot
                if x.ctrl != pid and self.has(x, "Rooted"):
                    self.say("%s is Rooted and will not be moved." % x.name)
                elif self.lock_away(x, None, name):
                    self.at_end.append(("back", who, x.card["id"], slot, name))
        elif k == "lock_glowing":
            v = yield from self.aim(pid, self.aims(pid, k), "%s: lock away" % name, {"do": "destroy", "args": ["surv"]})
            if v:
                x = self.perm(v[1])
                who = x.ctrl
                if who != pid and self.has(x, "Rooted"):
                    self.say("%s is Rooted and will not be moved." % x.name)
                else:
                    self.lock_away(x, None, name)
                yield from self.effect({"on": e["on"], "do": "purge", "args": [m.group(1)]}, who, None, card, {})
        elif k == "bring_back":
            for _ in range(C.NUMBER[m.group(1)]):
                opt = self.aims(pid, k)
                if not opt:
                    break
                i = yield from self.ask(pid, "scrounge", "%s: bring back whom from your discard pile?" % name, [{"label": "No more", "value": None, "tag": "pass"}] + opt)
                if i is None:
                    break
                yield from self.put_in(me.discard.pop(i), pid)
        elif k == "coffin":
            x = ctx.get("dead")
            if x is not None and not x.token and x.card["id"] in self.p[x.owner].discard:
                self.at_end.append(("coffin", x.owner, x.card["id"], pid, name))
                self.say("%s: %s will be back when the turn ends." % (name, x.name))
        elif k == "to_hand":
            g = ctx.get("gear")
            if g is not None and g in self.board and g.slot not in ("relic1", "relic2"):
                self.say("%s goes back to %s's hand." % (g.name, self.p[g.owner].name))
                self.leave(g, "hand")
        elif k == "top_deck":
            opt = self.aims(pid, k)
            if opt:
                i = yield from self.ask(pid, "scrounge", "%s: put whom on top of your deck?" % name, opt)
                me.deck.insert(0, me.discard.pop(i))
                self.say("%s puts %s on top of the deck." % (me.name, self.cards[me.deck[0]]["name"]))
        elif k in ("copy_gear", "copy_surv"):
            v = yield from self.aim(pid, self.aims(pid, k), ("%s: copy which?" % name) + (" There is only ever one of a Legend, so none of those." if k == "copy_surv" and any(x.card["type"] == "Legend" for x in self.survivors(pid)) else ""), {"do": "copy", "args": []})
            if v:
                c0 = self.perm(v[1]).card
                yield from self.copy_in(c0, pid, name)
                if k == "copy_surv" and any(q["do"] == "text" and C.TEXT["copy_again"].match(" ".join(q["args"])) for q in card["effects"]):
                    me.later.append((c0, name))
        elif k == "mile":
            if src is not None:
                src.miles = src.miles + 1 if me.drew_blood == self.turn_no else 0
                self.say("%s has %d Mile counter%s%s." % (name, src.miles, "" if src.miles == 1 else "s", "" if src.miles else ": nobody got through this turn"))
        elif k == "mile_win":
            if src is not None and src.miles >= int(m.group(1)):
                self.over = {"winner": pid, "why": "%s: %s has %d Mile counters" % (name, me.name, src.miles)}
        elif k == "move_rust":
            v = yield from self.aim(pid, self.aims(pid, k), "%s: take a Rust counter off" % name, {"do": "rustfrom", "args": []})
            if v:
                x = self.perm(v[1])
                to = [q for q in self.targets(pid, "any_kit") if self.perm(q["value"][1]) in self.rust_room() and self.perm(q["value"][1]) is not x]
                v2 = yield from self.aim(pid, to, "%s: put it on" % name, {"do": "jam", "args": ["1", "any_kit"]})
                if v2:
                    y = self.perm(v2[1])
                    x.rust -= 1
                    self.jam(y, 1)
                    whose = lambda q: "%s of %s" % (q.name, self.p[q.ctrl].name) if x.name == y.name else q.name      # 0.4.31 by hand: "from Old Billboard to Old Billboard"
                    self.say("%s moves a Rust counter from %s to %s (%d Rust%s)." % (name, whose(x), whose(y), y.rust, ", Seized" if self.seized(y) else ""))
        elif k == "break_rusty":
            v = yield from self.aim(pid, self.aims(pid, k), "%s: destroy" % name, {"do": "destroy", "args": ["kit"]})
            if v:
                yield from self.destroy(self.perm(v[1]), name)
        elif k == "works_stop":
            hit = self.aims(pid, k)
            for x in hit:
                self.jam(x, int(m.group(1)))
                x.stopped = pid
                if x.kind == "Rig":
                    x.crewed = False
            self.say("%s: all %d of %s's Gear, Rigs and Outposts are Rusted and Seized until %s's next turn." % (name, len(hit), foe.name, me.name))
        elif k == "rearrange":
            both = [{"label": "%s (%d cards)" % ("Your own deck" if q == pid else "%s's deck" % self.p[q].name, len(self.p[q].deck)), "value": q, "tag": "deck"} for q in (pid, o) if self.p[q].deck]
            if both:
                q = yield from self.ask(pid, "whose", "%s: look at the top of whose deck?" % name, both)
                pl = self.p[q]
                top = pl.deck[:int(m.group(1))]
                out, left = [], list(top)
                while len(left) > 1:
                    words = ("%s: the top of %s deck is %s. Which goes on top?" % (name, "your" if q == pid else "%s's" % pl.name, ", ".join(self.cards[c]["name"] for c in left))
                             if not out else "%s: and which comes after it?" % name)
                    i = yield from self.ask(pid, "order", words, [{"label": self.cards[c]["name"], "value": i, "card": self.cards[c], "tag": "take", "whose": q} for i, c in enumerate(left)],
                                            show=[self.cards[c] for c in left])
                    out.append(left.pop(i))
                pl.deck[:len(top)] = out + left
                self.say("%s puts the top %d cards of %s deck in a new order." % (name, len(top), "their own" if q == pid else "%s's" % pl.name))
        elif k == "look_each":
            yield from self.effect(dict(e, args="Look at the top card of target player's deck. You may put it on the bottom.".split(" ")), pid, src, card, ctx)
        elif k == "auction":
            shown = [(q, self.p[q].deck[0]) for q in (pid, o) if self.p[q].deck]
            me.auction = shown
            me.auction_tax, me.auction_any = int(m.group(1)), bool(m.group(2))
            if shown:
                words = " and ".join("%s (%s)" % (self.cards[c]["name"], "yours" if q == pid else foe.name) for q, c in shown)
                self.say("%s turns over %s." % (name, " and ".join("%s from %s's deck" % (self.cards[c]["name"], self.p[q].name) for q, c in shown)))
                yield from self.ask(pid, "look", "%s turns over %s. You may cast one of them this turn for %s more, while it is still on top" % (name, words, m.group(1)),
                                    [{"label": "Seen", "value": None, "tag": "pass"}], show=[self.cards[c] for _, c in shown])
        elif k == "trade":
            if foe.hand and me.hand:
                a = yield from self.ask(o, "offer", "%s: offer %s a card from your hand for one of theirs?" % (name, me.name), [{"label": "No trade", "value": None, "tag": "pass"}] + [
                    {"label": self.cards[c]["name"], "value": i, "card": self.cards[c], "tag": "take"} for i, c in enumerate(foe.hand)])
                if a is not None:
                    c0 = self.cards[foe.hand[a]]
                    b = yield from self.ask(pid, "swap", "%s offers %s. Give which card for it?" % (foe.name, c0["name"]), [{"label": "No trade", "value": None, "tag": "pass", "offered": c0}] + [
                        {"label": self.cards[c]["name"], "value": i, "card": self.cards[c], "tag": "take"} for i, c in enumerate(me.hand)], show=[c0])
                    if b is not None:
                        x, y = foe.hand.pop(a), me.hand.pop(b)
                        foe.hand.append(y)
                        me.hand.append(x)
                        self.say("%s and %s trade a card." % (me.name, foe.name))
        elif k == "gifts":
            a = None
            if foe.hand:
                a = yield from self.ask(o, "gift", "%s: give %s a card and draw %s, or give nothing and let them draw %s?" % (name, me.name, m.group(1), m.group(2)), [
                    {"label": "Give nothing", "value": None, "tag": "pass"}] + [{"label": "Give " + self.cards[c]["name"], "value": i, "card": self.cards[c], "tag": "discard"} for i, c in enumerate(foe.hand)])
            if a is None:
                self.draw(pid, int(m.group(2)))
                self.say("%s gives nothing. %s draws %s." % (foe.name, me.name, m.group(2)))
            else:
                me.hand.append(foe.hand.pop(a))
                self.draw(o, int(m.group(1)))
                self.say("%s gives %s a card and draws %s." % (foe.name, me.name, m.group(1)))
        elif k == "life_back":
            if self.last_ctrl is not None:
                self.gain(self.last_ctrl, int(m.group(1)))
        elif k == "free_open":
            me.free_open = True
            self.say("%s: %s may open one Stockpile card this turn without paying Keys." % (name, me.name))
        elif k == "vending":
            self.draw(pid, 1)
            self.say("%s draws 1." % me.name)
            if not self.over:
                r = yield from self.roll(pid, 6, name)
                self.say("%s rolls %d%s." % (name, r, ": it breaks" if r == 1 else ""))
                if r == 1 and src is not None and src in self.board:
                    self.leave(src)
        elif k == "debt_toll":
            if foe.debt:
                foe.tolls.append((int(m.group(1)), name))
                self.say("%s: every card %s casts this turn costs %s more." % (name, foe.name, m.group(1)))

    # ---------- the start and the end of a turn ----------
    def dawn(self, pid):
        """Before anything else in the turn."""
        for q in self.p:
            q.rad_ward, q.tolls, q.auction, q.free_open = 0, [], [], False
            q.pool = []
        self.extra_fights = 0
        for x in self.board:
            if x.stopped == pid:
                x.stopped = None
        self.weather = None
        for y in [y for q in (pid, self.opp(pid)) for y, _ in self.lines_of(q, "weather")]:
            w = yield from self.ask(pid, "weather", "%s: what is the weather this turn?" % y.name, [{"label": b, "value": a, "tag": "weather"} for a, b in WEATHERS])
            self.weather = w
            self.say("%s: %s." % (y.name, dict(WEATHERS)[w].split(":")[0]))
            if w == "acid":
                for q in (pid, self.opp(pid)):
                    self.add_rads(q, 1, y.name)
        yield from self.settle()

    def upkeep_lines(self, pid):
        """Lines of the upkeep that belong to no trigger: Lead Cellar, a Cloning Vat's second copy, a card locked away with Seed counters."""
        me = self.p[pid]
        for y, _ in self.lines_of(pid, "cellar"):
            if me.rads >= 10 and not self.over:
                yield from self.ask_sacrifice(pid, y.name)
        later, me.later = me.later, []
        for c0, why in later:
            yield from self.copy_in(c0, pid, why)
        for s in me.seeds:
            if s["n"] >= s["need"] and me.life >= s["life"] and not self.over:
                self.over = {"winner": pid, "why": "%s: %s has %d Seed counters and %d Life" % (s["card"]["name"], me.name, s["n"], me.life)}
            elif not self.over:
                s["n"] += 1
                self.say("%s has %d Seed counter%s." % (s["card"]["name"], s["n"], "" if s["n"] == 1 else "s"))
        if not self.over:
            yield from self.settle()

    def dusk(self):
        """When the turn ends: a coffin opens, a quarantine is lifted."""
        due, self.at_end = self.at_end, []
        for d in due:
            if self.over:
                return
            own = self.p[d[1]]
            if d[0] == "coffin":
                if d[2] in own.discard:
                    own.discard.remove(d[2])
                    yield from self.put_in(d[2], d[1], d[3], why="%s: " % d[4])
            elif d[2] in own.exile:
                yes = yield from self.ask(d[1], "comeback", "%s: bring %s back now, spent?" % (d[4], self.cards[d[2]]["name"]),
                                          [{"label": "Bring it back", "value": True, "tag": "yes"}, {"label": "Leave it locked away", "value": False, "tag": "no"}])
                if yes:
                    own.exile.remove(d[2])
                    yield from self.put_in(d[2], d[1], slot=d[3], tapped=True)
        yield from self.settle()

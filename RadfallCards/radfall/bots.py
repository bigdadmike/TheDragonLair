"""RADFALL: the Card Game - a rival that makes legal, sensible plays (GEM-343, NetRunner; GEM-582, Duet).

choose(g) answers g.pending for whoever must decide. It only ever picks from the options the engine offers,
so it cannot make an illegal play. It reads nothing a player in that seat could not see. play_out(g) runs a whole
game with bots in every seat and returns a shorthand journal for the tester.

How well it plays follows the welcome's difficulty (brain_of). Every brain keeps its shots off its own side.
  story    the easy-going rival: it stays home when your whole crew could reach its Life, forgets your Citadel, and holds a card back
           if one line of it is idle.
  thick    plans each fight before it sends anyone: who you would block, what it loses, and what can come back at it. It goes for a
           complete or Standing Citadel, and uses a healing card while healing still helps.
  master   plays as thick does, and with a card in hand that cancels yours it keeps the Sites to pay for it. You start with less Life.
g.brains = ("story", "thick") gives each seat its own, for tests and tables.
"""
import random

from . import cards as C
from .engine import kwn

GOOD_ON_OWN = ("heal", "pump", "buff", "untap")


def brain_of(g, pid):
    b = getattr(g, "brains", None)
    return b[pid] if b else g.difficulty


def plans(g, pid):
    """True for a rival that thinks a fight through; False for the easy-going one on Story-heavy."""
    return brain_of(g, pid) != "story"


def _val(g, x):
    p, t = g.stats(x)
    return p * 2 + t + (4 if x.slot == "chief" else 0) + len(g.keywords(x))


def _card_score(g, pid, o):
    """How much the bot wants to cast this option now."""
    c = o["card"]
    me = g.p[pid]
    k = c["kind"]
    s = C.mv(c) + 1
    once, each = C.self_rads(c)
    more = once + 2 * each
    if RAD_SENSE:
        more += _paid_in_rads(g, pid, o)
        if g.lines_of(pid, "cellar"):
            more = 0                                # the Lead Cellar: Rads can't end it for us
    if me.rads + more >= 8 and (more or not RAD_SENSE):
        return -30                                  # it would walk us toward Glow Out
    if RAD_SENSE and me.rads >= 5 and any(e["do"] == "text" and C.TEXT["cellar"].match(" ".join(e["args"])) for e in c["effects"]) and not g.lines_of(pid, "cellar"):
        return 45
    if plans(g, pid) and _idle_card(c):
        return -30                                  # nothing on it runs yet: keep the money
    if o.get("slot") in ("relic1", "relic2"):
        return 50                                   # free, and needed for The Citadel Stands
    if o.get("slot") == "chief":
        return 40
    if o.get("slot") == "icon":
        return -30 if OWN_SWEEP and _own_sweep(g, pid, c) < -30 else 30
    if k in ("Survivor", "Legend", "Icon"):
        s += 6
    elif k == "Rig":
        s += 2 if g.survivors(pid) else -5
    elif k == "Gear":
        s += 3 if g.survivors(pid) else -6
    elif k in ("Tactic", "Plan"):
        s += _spell_use(g, pid, c)
    elif k == "Outpost":
        s += 3
    if "keys" in o:
        s += 2
    if o.get("shardcast"):
        s += 2
    if o["label"].startswith("Cast") and "on Debt" in o["label"]:
        s -= 3
    return s


# By hand on 0.4.29, chapter six on Master: The Changed called Glow Leviathan ("each other survivor gets -2/-2") with seventeen of their own small people out,
# and buried them all to be rid of four of mine. What the arrival would cost us is weighed now.
OWN_SWEEP = True


def _own_sweep(g, pid, c):
    """What a card that weakens everybody else as it arrives would be worth: theirs that fall, less ours that do. 0 when it does no such thing."""
    net = 0
    for e in c["effects"]:
        m = C.TEXT["shrink_others"].match(" ".join(e["args"])) if e["do"] == "text" else None
        if m:
            b = -_pair(m.group(1))[1]
            down = lambda q: sum(_prize(g, x) for x in g.survivors(q) if g.stats(x)[1] - x.damage <= b and not (g.has(x, "Rooted") and not x.rooted_used))
            net += down(1 - pid) - down(pid)
    return net


# By hand on 0.4.24, chapter six: at 8 Rads the rival cast nothing at all for two turns, seven ready Sites and seven cards, a Lead Cellar among them.
# A card that gives us no Rads was held back like one that does, and the Rads a Site charges for its Heat were not counted.
RAD_SENSE = True


def _paid_in_rads(g, pid, o):
    """Rads that paying for this card would give us (The Ashfield, for its Heat)."""
    c, v = o["card"], o.get("value") or ("",)
    if c["vault"] or o.get("shardcast") or o.get("slot") in ("relic1", "relic2") or v[0] != "cast":
        return 0
    plan = g.plan_payment(pid, c["cost"], g.cost_of(pid, c, o.get("slot"))[0], less=v[3] if len(v) > 3 else 0, card=c)
    return sum(1 for x, f in plan or [] if f and x.card.get("rad_on") == f)


HOLD_JAM = True
KEEP_JAM = True                                          # False: The Sealed's one Signal Jammer went on Spring Planting, a 2-cost card that finds a Site (0.4.30 by hand, chapter seven)


def _bigger_to_come(g, pid):
    """Does the other side's Stockpile, which lies open for all to see, still hold a Tactic or a Plan of 3 Keys or more that they can pay for?"""
    foe = g.p[1 - pid]
    return not g.stockpile_shut(1 - pid) and any(not v["used"] and g.cards[v["id"]]["kind"] in ("Tactic", "Plan") and 3 <= g.key_cost(1 - pid, g.cards[v["id"]]) <= foe.keys
                                                 for v in foe.vault)


def _idle_card(c):
    """A Gear or an Outpost with no line the table carries out."""
    return (c["kind"] in ("Gear", "Outpost") and bool(c["effects"]) and not c.get("keywords") and not c.get("makes") and not c.get("any")
            and all(e["do"] == "text" and not C.text_ok(c, " ".join(e["args"])) for e in c["effects"]))


def _spell_use(g, pid, c):
    """Is there a point casting this Tactic or Plan right now? Negative means hold it."""
    if plans(g, pid):
        return _line_use(g, pid, c)
    opp = 1 - pid
    s = 0
    for e in c["effects"]:
        d, a = e["do"], e["args"]
        if d == "tapx" and _own_goal(g, pid, e):
            return -40
        if d in ("destroy", "bounce", "tapx", "steal"):
            s += 5 if (g.survivors(opp) if d == "destroy" else _movable(g, opp) if d != "steal" else [x for x in g.mine(opp) if x.kind == "Gear"]) else -20
        elif d == "damage":
            s += 4 if _worth_aiming(g, pid, e) else -20
        elif d in ("pump", "buff"):
            s += 3 if g.survivors(pid) and g.phase == "fight" else -20
        elif d == "heal":
            s += 2 if any(x.damage for x in g.survivors(pid)) else -20
        elif d == "purge":
            s += 6 if g.p[pid].rads >= 4 else -20
        elif d == "gain_life":
            s += 3 if g.p[pid].life <= 20 else 0
        elif d == "rads":
            s += 5 if (len(a) < 2 or a[1] != "self") else (-4 if g.p[pid].rads + int(a[0]) < 8 else -40)
        elif d in ("draw", "token", "keys", "scrounge", "dig", "shard"):
            s += 3
        elif d == "jam":
            s += 4 if any(x.kind in ("Gear", "Rig", "Outpost") for x in g.mine(opp)) else -20
        elif d == "untap":
            s -= 20 if not any(x.tapped for x in g.survivors(pid)) else 0
        elif d == "discard":
            s += 3 if g.p[opp].hand else -20
        elif d == "text":
            s -= 1
    return s


def _worth_aiming(g, pid, e):
    """Is there anything on the other side for this shot? An "attacking survivor" shot in our own fight finds only our own people."""
    a = e["args"]
    what = a[1] if len(a) > 1 else "any"
    if what not in ("any", "surv", "attacker", "their"):
        return True
    return any(o["value"][0] == "player" and o["value"][1] != pid or o["value"][0] == "perm" and g.perm(o["value"][1]).ctrl != pid for o in g.targets(pid, what))


def _own_goal(g, pid, e):
    """An ability that could only land on our own side."""
    do, a = e.get("do"), e.get("args") or []
    if do == "damage":
        return not _worth_aiming(g, pid, e)
    if do == "tapx" and a and a[0] == "attacker":
        return not any(x.attacking for x in g.survivors(1 - pid))
    return False


def _target(g, pid, d):
    if plans(g, pid):
        return _aim(g, pid, d)
    opts = d["options"]
    e = opts[0].get("effect") or {}
    do = e.get("do", "")
    opp = 1 - pid
    best, bi = None, 0
    for i, o in enumerate(opts):
        kind, ref = o["value"] if isinstance(o["value"], tuple) else ("perm", o["value"])      # "who carries it?" names a card in play (0.4.17: it stopped a Story-heavy game)
        if kind == "player":
            s = (6 if ref == opp else -50) if do in ("damage", "rads") else (5 if ref == pid else -50)
            if do == "damage" and ref == opp and g.p[opp].life <= int(e["args"][0]):
                s = 100
        else:
            x = g.perm(ref)
            own = x.ctrl == pid
            if do in GOOD_ON_OWN:
                s = (_val(g, x) + (5 if x.attacking or x.blocking else 0) + (4 if do == "heal" and x.damage else 0)) if own else -50
            elif do == "damage":
                n = int(e["args"][0])
                t = g.stats(x)[1] - x.damage
                s = -50 if own else (_val(g, x) + 6 if n >= t + max(0, kwn(g.keywords(x), "Hardened") - x.hard_used) else 1)
            elif do == "jam":
                s = -50 if own else (6 if x.slot in ("relic1", "relic2") else 3 if x.att is not None or x.kind == "Rig" else 1) + (4 if x.rust == 2 else 0) - (9 if x.rust >= 3 else 0)
            else:
                s = -50 if own else _val(g, x) + (5 if x.attacking else 0) + (6 if x.slot in ("relic1", "relic2") else 0)
            if SEE_ROOTED and do in ("tapx", "bounce") and not own and g.has(x, "Rooted"):
                s = 0                                        # even an easy-going rival can read (0.4.28, by hand: Stun Baton went on Wenna)
        if best is None or s > best:
            best, bi = s, i
    return bi


def choose(g):
    d = g.pending
    pid, kind, opts = d["pid"], d["kind"], d["options"]
    me, opp = g.p[pid], 1 - pid
    if kind == "die":
        return random.Random(g.seed * 1000 + len(g.answers)).randrange(len(opts))      # its own dice: the game's roller must not move, or a saved game would not rebuild
    if kind == "stand":                                  # after the fight: the best of them is home again
        return max(range(1, len(opts)), key=lambda i: sum(g.stats(g.perm(opts[i]["uid"]))[:2]))
    if kind == "yesno":
        return 0
    if kind == "mulligan":
        sites = sum(1 for c in me.hand if g.cards[c]["kind"] == "Site")
        return 1 if (sites < 2 or sites > 5) and me.mulligans == 0 else 0
    if kind == "debt":
        return 0 if me.life <= 12 else 1
    if kind == "discard":
        sites_out = sum(1 for x in g.mine(pid) if x.kind == "Site")
        def keep(o):
            c = o["card"]
            if c["kind"] == "Site":
                return 9 if sites_out < 6 else 0
            return 8 - abs(C.mv(c) - min(sites_out + 1, 5))
        return min(range(len(opts)), key=lambda i: keep(opts[i]))
    if kind == "scrounge" and opts[-1].get("card") is not None and opts[-1]["card"]["kind"] in C.SURV_TYPES:
        return max(range(len(opts)), key=lambda i: C.mv(opts[i]["card"]) if opts[i].get("card") else -1)
    if kind == "scrounge":
        takes = [i for i, o in enumerate(opts) if o["tag"] == "take"]
        return max(takes, key=lambda i: C.mv(opts[i]["card"])) if takes else 0
    if kind == "give":
        if KEEP_RELICS and all(g.perm(o["value"]).kind == "Gear" for o in opts):       # their Relic goes before a thing of ours that is any use, and a Relic of ours goes last
            ours = lambda y: y.slot in ("relic1", "relic2") and y.owner == pid
            return min(range(len(opts)), key=lambda i: (ours(g.perm(opts[i]["value"])), not _sheds(g, g.perm(opts[i]["value"])), C.mv(g.perm(opts[i]["value"]).card), i))
        return min(range(len(opts)), key=lambda i: (g.perm(opts[i]["value"]).slot is not None, g.perm(opts[i]["value"]).slot in ("relic1", "relic2", "chief", "icon"),
                                                    _prize(g, g.perm(opts[i]["value"])) if g.is_surv(g.perm(opts[i]["value"])) else C.mv(g.perm(opts[i]["value"]).card)))
    if kind == "search":
        return max(range(len(opts)), key=lambda i: (opts[i]["card"]["kind"] != "Site", C.mv(opts[i]["card"])))
    if kind == "dig":
        sites_out = sum(1 for x in g.mine(pid) if x.kind == "Site")
        gone = []
        for i, o in enumerate(opts):
            c = o["card"]
            want = (c["kind"] == "Site") == (sites_out < 5) or (c["kind"] != "Site" and C.mv(c) <= sites_out + 1)
            if not want:
                gone.append(i)
        return gone
    if kind == "look":
        return len(opts) - 1 if len(opts) > 1 and opts[-1]["card"]["kind"] != "Site" else 0
    if kind == "haul":
        return 0
    if kind == "target":
        return _target(g, pid, d)
    if kind == "counter":
        c = opts[0].get("against") or {}
        tolls = [i for i, o in enumerate(opts) if o.get("tag") == "ability"]
        if tolls:
            return tolls[0]                              # a Toll costs nothing but the use
        size = 2 * c["cost"].get("keys", 1) if c.get("vault") else C.mv(c)      # 0.4.15 by hand: Stockpile cards cost Keys, so they all read as 0 and were let through
        if HOLD_JAM and not c.get("vault") and size < 3 and _bigger_to_come(g, pid) and _line_use(g, opp, c) <= 5:
            return 0                                     # 0.4.24 by hand: the one Jammer went on a card that draws a card, and The Long Walk Out had no answer
        if KEEP_JAM and not c.get("vault") and size < 3 and all((o.get("card") or {}).get("vault") for o in opts[1:]) and _line_use(g, opp, c) <= 5:
            return 0                                     # a Stockpile answer is spent for the whole game: it waits for a card that matters
        if KEEP_ANSWER and brain_of(g, pid) == "master" and len(opts) > 2 and size >= (4 if c.get("vault") else 2):
            soft = len(g.sources(opp)) >= 2              # "unless they pay 2", and they can
            rank = lambda o: 9 if not o.get("card") else (5 if soft else 0) if any(e["do"] == "text" and C.TEXT["unless_pays"].match(" ".join(e["args"])) for e in o["card"]["effects"]) else 3 if o["card"].get("vault") else 1
            return min(range(1, len(opts)), key=lambda i: (rank(opts[i]), i))      # the Jammer is for when nothing else will do
        return 1 if len(opts) > 1 and size >= (4 if c.get("vault") else 2) else 0
    if kind == "toll":
        return 0
    if kind == "purge_who":                              # take Rads off the Changed (they feed on them) unless ours are the danger
        foe = g.p[opp]
        return 1 if C.fac_id(g.factions, foe.deckinfo.get("faction", "")) == "glow" and me.rads < 5 and foe.rads >= 2 else 0
    if kind == "seized":
        mine = [i for i, o in enumerate(opts) if g.perm(o["value"]).ctrl != pid]
        return mine[0] if mine else 0                    # theirs before ours
    if kind == "rig":
        return max(range(len(opts)), key=lambda i: g.stats(g.perm(opts[i]["value"]))[0])      # the biggest Rig
    new = _new_question(g, pid, kind, d, opts)
    if new is not None:
        return new
    if kind == "at_icon":
        return _goes_for_it(g, pid, d)
    if kind == "icon_hits":
        return _icon_hits(g, pid, opts)
    if kind == "home":
        return 0                                         # the weakest is listed first
    if kind == "may":                                    # an optional payment on arrival: yes while there is money left over for the turn
        return 0
    if kind == "respond":
        best, bi = 0, 0
        for i, o in enumerate(opts[1:], 1):
            if o["tag"] in ("shard", "crewpick"):     # crewpick: only a person is offered it
                s = 0
            elif o["tag"] == "ability":
                s = _ability_use(g, pid, o)
            elif o["tag"] == "crew":
                s = _crew_to_block(g, pid, o)
            else:
                s = _spell_use(g, pid, o["card"])
            if s > best:
                best, bi = s, i
        return bi
    if kind == "attackers":
        return (_plan_fight if plans(g, pid) else _attackers)(g, pid, opts)
    if kind == "block":
        return (_plan_block if plans(g, pid) else _block)(g, pid, d)
    if kind == "main":
        return _main(g, pid, opts)
    return 0


def _work_done(x):
    """An Outpost that only did something as it arrived (Old Billboard): Rust on it hurts nobody. (0.4.19 by hand: The Lens scrubbed one for four turns.)"""
    c = x.card
    return x.kind == "Outpost" and not c["uses"] and not c["grants"] and all(e["on"] == "enter" for e in c["effects"])


def _attackers(g, pid, opts):
    opp = 1 - pid
    me, foe = g.p[pid], g.p[opp]
    blockers = [b for b in g.survivors(opp) if not b.tapped]
    mine = [g.perm(o["value"]) for o in opts]
    powers = sorted(g.stats(x)[0] for x in mine)
    through = sum(powers[:max(0, len(mine) - len(blockers))])       # the least that gets past if every blocker blocks
    if through >= foe.life:
        return list(range(len(opts)))                               # that is the game
    foe_back = sum(g.stats(x)[0] + g.push_ahead(opp) for x in g.survivors(opp))         # what can come back at us next turn
    if LAST_THROW and mine and _doomed(g, pid):
        return list(range(len(opts)))                              # even the easy-going rival sees that waiting is over (GEM-698)
    in_danger = foe_back >= me.life
    swarm = len(mine) >= len(blockers) + 2 and me.life - foe_back > 6
    pick = []
    for i, x in enumerate(mine):
        p, t = g.stats(x)
        hard = kwn(g.keywords(x), "Hardened")
        can_stop = [b for b in blockers if g.can_block(b, x)]
        evasive = not can_stop
        killers = [b for b in can_stop if g.stats(b)[0] - hard >= t]
        walls = [b for b in can_stop if g.stats(b)[1] > p]
        if evasive:
            pick.append(i)
            continue
        if in_danger:
            continue                                                # stay home and block
        if x.slot == "chief" and killers:
            continue                                                # the Chief does not walk into a spear
        if not killers:
            pick.append(i)                                          # nothing over there can kill it
        elif swarm and x.slot != "chief":
            pick.append(i)                                          # we outnumber them and can afford the swing back
        elif all(g.stats(b)[1] <= p for b in killers) and _val(g, x) <= min(_val(g, b) for b in killers) and not walls:
            pick.append(i)                                          # a trade we come out ahead on
    return pick


def _block(g, pid, d):
    opts = d["options"]
    a = g.perm(opts[0]["attacker"])
    me = g.p[pid]
    if opts[0]["label"].startswith("No more"):          # a second blocker: only to finish a kill the first can't make alone
        first = [x for x in g.survivors(pid) if x.blocking == a.uid]
        have = sum(g.stats(x)[0] for x in first)
        need = g.stats(a)[1] - a.damage
        if have >= need:
            return 0
        for i, o in enumerate(opts[1:], 1):
            b2 = g.perm(o["value"])
            if have + g.stats(b2)[0] >= need and b2.slot != "chief":
                return i
        return 0
    ap, at = g.stats(a)
    incoming = sum(g.stats(x)[0] for x in g.board if x.attacking and x.ctrl != pid and x.at is None)
    must = incoming >= me.life or (a.slot == "chief" and me.reck + ap >= 15) or (_glow(g, a) and me.rads + _glow(g, a) >= 10)
    best, bi = 0, 0
    for i, o in enumerate(opts[1:], 1):
        b = g.perm(o["value"])
        bp, bt = g.stats(b)
        kills = bp >= at - a.damage
        lives = bt - b.damage > ap or (g.has(b, "Rooted") and not b.rooted_used) or kwn(g.keywords(b), "Hardened") >= ap
        s = 0
        if kills and lives:
            s = 10
        elif lives:
            s = 6
        elif kills and _val(g, b) <= _val(g, a):
            s = 5
        elif must:
            s = 3 - _val(g, b) / 20.0
        if b.slot == "chief" and not lives:
            s = 1 if must and incoming >= me.life else 0
        if s > best:
            best, bi = s, i
    return bi


SITE_FOR_BOTH = True                                     # False: with two peoples in one deck the rival always played the first one's Site, and sat on cards it had the numbers for (0.4.30)


def _site_worth(g, pid, o):
    """Which Site a deck with two peoples needs: the one that makes what the cards in hand and the Citadel still lack, and lets something be cast now."""
    me, c = g.p[pid], o["card"]
    mine = [x for x in g.mine(pid) if x.kind == "Site"]
    makes = lambda k, f: bool(k.get("any")) or f in (k.get("makes") or [])
    ready = sum(1 for x in mine if not x.tapped)
    want = [(g.cards[i], 1.0) for i in me.hand] + [(g.cards[st["id"]], {"chief": 1.5, "lieutenant": 0.8, "warden": 0.8}.get(slot, 0.3)) for slot, st in me.cit.items() if st["state"] == "zone"]
    want = [(k, w) for k, w in want if k["kind"] != "Site" and not k.get("vault") and _fits(g, pid, k)]

    def lacks(k, more):
        return sum(max(0, n - sum(1 for x in mine if makes(x.card, f)) - (1 if more and makes(c, f) else 0)) for f, n in (k["cost"].get("pips") or {}).items())

    s, now = 0.0, 0
    for k, w in want:
        was, then, size = lacks(k, False), lacks(k, True), C.mv(k)
        s += w * (was - then) * (3 if size <= len(mine) + 1 else 2 if size <= len(mine) + 3 else 1)
        if not then and size <= ready + (0 if c.get("enters_tapped") else 1):
            now = max(now, size)
    return s + 1.5 * now + (0.5 if c.get("enters_tapped") else 0) + (0.2 if o["value"][1] == "ground" else 0)


def _main(g, pid, opts):
    me = g.p[pid]
    by = {}
    for i, o in enumerate(opts):
        by.setdefault(o["tag"], []).append(i)
    if "site" in by:                                     # a Site every turn; Gate and Well first (they come in ready)
        def site_rank(i):
            o = opts[i]
            v = o["value"]
            c = o["card"]
            return (0 if v[1] == "ground" else 1, c.get("enters_tapped", False), 0 if me.deckinfo["faction"] in c.get("makes", []) else 1)
        if SITE_FOR_BOTH and len(set(me.deckinfo.get("factions") or [])) > 1:
            return max(by["site"], key=lambda i: (_site_worth(g, pid, opts[i]), -i))
        return min(by["site"], key=site_rank)
    if "fight" in by and COUNT_TOGETHER and plans(g, pid):
        ready, each = [x for x in g.mine(pid) if g.attack_ok(x)], g.gate_tax(pid)
        if _sure(g, pid, ready, min(len(ready), len(g.sources(pid)) // each) if each else len(ready)):
            return by["fight"][0]                        # this turn is won if they can't answer: nobody digs, nothing is spent first
    casts = [(i, _card_score(g, pid, opts[i])) for i in by.get("cast", [])]
    casts = [c for c in casts if c[1] > 0]
    if KEEP_ANSWER and casts and brain_of(g, pid) == "master":
        casts = _keep_an_answer(g, pid, opts, casts)
    more = _worth_adding(g, pid, opts, by)
    if more is not None and not casts:
        return more
    if casts and "fight" in by and plans(g, pid) and g.gate_tax(pid):
        casts = _after_the_gate(g, pid, opts, casts)
    if casts:
        return max(casts, key=lambda t: t[1])[0]
    for i in by.get("crew", []):
        rig = g.perm(opts[i]["uid"])
        crew = [g.perm(u) for u in opts[i]["value"][2]]
        if not rig.sick and (_crew_pays(g, pid, opts[i]) if plans(g, pid) else int(rig.card.get("power", 0)) > sum(g.stats(x)[0] for x in crew)):
            return i
    for i in by.get("equip", []):
        gear = g.perm(opts[i]["gear"])
        if gear.att is None:                             # put loose gear on the best body, once
            best = max((j for j in by["equip"] if opts[j]["gear"] == gear.uid), key=lambda j: _val(g, g.perm(opts[j]["uid"])))
            return best
    for i in by.get("scrub", []):
        x = g.perm(opts[i]["uid"])
        if (g.seized(x) or x.slot in ("relic1", "relic2") or x.att is not None) and not _work_done(x):
            return i
    if me.shards >= 6 and "shard" in by:
        return by["shard"][0]                            # at the cap, a spare Shard is better spent on a look ahead
    if "debtrad" in by and me.rads <= 2:
        return by["debtrad"][0]                          # Kettle & Harrow: a Rad is cheaper than a point of Life every turn, for a while
    for i in by.get("own", []):
        if _own_way(g, pid, opts[i]["effect"], casts, "fight" in by):
            return i
    if "stand" in by and "fight" not in by and any(g.stats(x)[1] >= 2 for x in g.down(pid)):
        return by["stand"][0]
    for i in by.get("ability", []):
        e = opts[i].get("effect") or {}
        if _own_goal(g, pid, e):
            continue
        if _priced(g, pid, opts[i]) is False:
            continue
        if e.get("do") == "purge" and me.rads == 0:
            continue
        if e.get("do") == "heal" and not any(x.damage for x in g.survivors(pid)):
            continue
        if e.get("do") in ("untap", "echo_next", "loose", "pump"):
            continue
        if e.get("do") == "text" and _line_ability(g, pid, " ".join(e["args"])) <= 0:
            continue
        if PEEK_HOME and _peeks(e):
            continue                                     # it makes nothing of what it sees, and has one fewer to block
        if LOOK_HOME and brain_of(g, pid) == "master" and _only_looks(e) and _stays_for(g, pid, g.perm(opts[i]["uid"])):
            continue
        if opts[i].get("paid") and any(o["tag"] == "cast" for o in opts):
            continue                                     # spend on cards first
        x = g.perm(opts[i]["uid"])
        if g.is_surv(x) and g.attack_ok(x) and "fight" in by and g.stats(x)[0] >= 2:
            continue                                     # it would rather swing
        return i
    if "fight" in by:
        return by["fight"][0]
    return by["end"][0]


PEEK_HOME = True                                         # False: Vesper, 3/5, was spent every turn to look at my hand, and four and four more came in past her (0.4.31 by hand)


def _peeks(e):
    return e.get("do") == "text" and bool(C.TEXT["look_hand"].match(" ".join(e["args"])))


# 0.4.29 by hand: Sister Kel, 5/5 with her Crown, was spent every turn to put three cards in order, so for eight turns she neither fought nor stood in anybody's way.
# Only the Master rival does it: it wins no more games by it (116 of 224 against 113), and with both sides doing it Weirborn and The Sealed sat at their gates five rounds longer.
LOOK_HOME = True


def _only_looks(e):
    return e.get("do") == "dig" or (e.get("do") == "text" and C.more_line(" ".join(e["args"]))[0] == "rearrange")


def _stays_for(g, pid, x):
    """Is x worth more awake, as somebody who can block, than spent on a look at a deck?"""
    if x is None or not g.is_surv(x) or x.tapped:
        return False
    p, t = g.stats(x)
    return t >= 3 and p >= 2 and sum(g.stats(y)[0] for y in g.survivors(1 - pid)) >= 4


# ---------- the rival that thinks a fight through (GEM-582) ----------
BATTERY = True
BY_THE_CARD = True      # 0.4.25: "Draw 3 cards" read the same as "Draw 1", and 1 Rad cost as much as 5, so Cascade was never cast in 200 games


def _line_use(g, pid, c):
    """What each line of this Tactic or Plan is worth now. An idle line costs nothing; a card with no useful line is held."""
    opp, me, foe = 1 - pid, g.p[pid], g.p[1 - pid]
    fight = g.phase == "fight"
    good, bad = 0, 0
    for e in c["effects"]:
        d, a = e["do"], e["args"]
        v = 0
        if d in ("destroy", "steal"):
            what = a[0]
            pool = ([x for x in g.mine(opp) if x.kind == {"gear": "Gear", "outpost": "Outpost", "rig": "Rig"}[what]] if what in ("gear", "outpost", "rig") else g.survivors(opp))
            v = 5 + max(_prize(g, x) for x in pool) / 4.0 if pool else 0
        elif d == "bounce":
            v = (_prize_all(g, opp) - _prize_all(g, pid) if a[0] == "all" else _prize_all(g, opp)) / 5.0 if a[0].startswith("all") else (5 if _movable(g, opp) else 0)
        elif d == "tapx":
            if a[0] == "all_their":
                awake = [x for x in g.survivors(opp) if not x.tapped]
                v = 3 * len(awake) if g.phase == "main" and g.turn == pid and g.can_attack(pid) and (not CLEAR_FIRST or _cleared(g, pid, awake) > 3) else 0
            else:                                        # stop an attacker, or clear a blocker out of the way
                ours = g.turn == pid and not fight and g.can_attack(pid)
                there = _movable(g, opp)
                v = 5 if any(x.attacking or (not x.tapped and ours) for x in there) else 0
                if v and CLEAR_FIRST and ours and "lock" not in a and max([_cleared(g, pid, [x]) for x in there if not x.tapped] or [0]) <= 0.5:
                    v = 0
        elif d == "damage":
            n = int(a[0])
            what = a[1] if len(a) > 1 else "any"
            if what in ("each_opp", "opp"):
                v = 100 if foe.life <= n else 4
            elif what in ("all_surv", "all_their"):
                theirs = sum(_prize(g, x) for x in g.survivors(opp) if _falls(g, x, n))
                ours = sum(_prize(g, x) for x in g.survivors(pid) if _falls(g, x, n)) if what == "all_surv" else 0
                v = (theirs - ours) / 3.0
            else:
                v = max([_shot(g, pid, x, n) for x in g.survivors(opp) if what != "attacker" or x.attacking] + [(100 if foe.life <= n else 1.5) if what == "any" else 0] + [0])
                if c.get("vault") and v < 3 + SMALL / 3.0:
                    v = 0                                # Keys don't come back (Dexter, 0.4.17: an Emergency Flare spent on a 1/1)
        elif d in ("pump", "buff"):
            pa, pb = _pair(a[0])
            who = a[1] if len(a) > 1 else "this"
            if not fight:
                v = 0
            elif pa < 0:                                 # "-3 strike": only good on theirs
                v = max([_swing_of(g, x, pa, pb) for x in g.survivors(opp)] + [0])
            elif who == "all_own":
                v = sum(max(0, _swing_of(g, x, pa, pb)) for x in g.survivors(pid))
            else:
                v = max([_swing_of(g, x, pa, pb) for x in g.survivors(pid)] + [0])
        elif d == "heal":
            v = 2 if any(x.damage for x in g.survivors(pid)) else 0
        elif d == "purge":
            v = 6 if me.rads >= 4 or (me.rads and _whole(g, pid) and me.rads >= 3) else 0
        elif d == "gain_life":
            short = _coming(g, pid)
            v = 9 if fight and g.turn != pid and short >= me.life > short - int(a[0]) else 4 if me.life <= 20 or (_whole(g, pid) and me.life < 24) else 0
        elif d == "rads":
            n = int(a[0])
            if len(a) > 1 and a[1] != "self":
                v = 100 if foe.rads + n >= 10 else 5
            else:
                bad += 60 if me.rads + n >= 7 else n * (0.8 + 0.3 * me.rads) if BY_THE_CARD else 4
        elif d in ("draw", "token", "keys", "scrounge", "dig", "shard"):
            v = 3 if not (d == "draw" and len(me.deck) <= int(a[0]) + 3) else -30
            if BY_THE_CARD and d == "draw" and v > 0:
                v = 1.5 + 1.5 * int(a[0])
        elif d == "jam":
            v = 4 if any(x.kind in ("Gear", "Rig", "Outpost") and not g.seized(x) for x in g.mine(opp)) else 0
        elif d == "untap":
            v = 2 * sum(1 for x in g.survivors(pid) if x.tapped) if g.turn != pid or not fight else 0
            if BATTERY and c.get("vault") and sum(_prize(g, x) for x in g.survivors(pid) if x.tapped) < 24:
                v = 0                                    # Keys don't come back (0.4.29 by hand: a Spare Battery spent so that Sister Kel could look at her deck twice)
        elif d == "discard":
            v = (3 if g.p[opp].hand else 0) if len(a) < 2 or a[1] != "self" else -1
        elif d == "debt":
            v = 3 if len(a) > 1 and a[1] == "opp" else -1
        elif d == "text":
            v = _text_use(g, pid, " ".join(a), c)
        good, bad = good + max(0, v), bad + max(0, -v)
    if good <= 0:
        return -40
    return good - bad


def _text_use(g, pid, t, c=None):
    opp, me, foe = 1 - pid, g.p[pid], g.p[1 - pid]
    T = C.TEXT
    key, m = C.more_line(t)
    if key:
        return _new_use(g, pid, key, m, c)
    if C.SWEEP.match(t):                                 # everything goes: only when they have more out than we do
        mine, theirs = _prize_all(g, pid, True), _prize_all(g, opp, True)
        m = C.SWEEP.match(t).group(1)
        return -60 if m and me.rads + int(m) >= 10 else (theirs - mine * 1.3) / 3.0
    if T["long_walk"].match(t):
        return (_prize_all(g, opp) - _prize_all(g, pid)) / 4.0 + 2
    if T["debt_bleed"].match(t):
        return 100 if foe.debt >= foe.life else 2 * foe.debt
    if T["no_attacks"].match(t):
        return 8 if g.turn != pid and _coming(g, pid) >= me.life else 0
    if T["all_purge"].match(t):
        return 5 if me.rads >= 4 and me.rads >= foe.rads else -3 if foe.rads > me.rads else 0
    if T["break_kit"].match(t):
        return 5
    if T["temp_control"].match(t):
        return 4 if g.turn == pid and g.phase == "main" else 0
    if T["ledger"].match(t):
        return 100 if foe.debt >= int(T["ledger"].match(t).group(1)) else 4
    if T["archive"].match(t):
        return 6 if me.rads + int(T["archive"].match(t).group(1)) < 8 else -60
    if T["lose_life"].match(t):
        return 100 if foe.life <= int(T["lose_life"].match(t).group(1)) else 3
    if C.RETURN.match(t):
        return 4 if any(g.cards[i]["kind"] in ("Survivor", "Legend") for i in me.discard) else 0
    if T["debt_rads"].match(t):
        return 2 * foe.debt
    if any(T[k].match(t) for k in ("jam_all", "double_rust")):
        return 1.5 * sum(1 for x in g.mine(opp) if x.kind in ("Gear", "Rig", "Outpost") and not g.seized(x) and (x.rust or T["jam_all"].match(t)))
    if any(T[k].match(t) for k in ("scraps", "terraform", "rig_token", "tithe", "anthem", "debt_scrap", "unless_pays")) or t == "Put a Scrap token into play.":
        return 3
    return 0


def _pair(s):
    a, b = s.split("/")
    return int(a), int(b)


def _whole(g, pid):
    """This side's Citadel is complete or Standing: its Life and its Rads are worth guarding."""
    return g.p[pid].complete or g.p[pid].standing


def _prize(g, x):
    """What it is worth to be rid of x (or to keep it)."""
    p, t = g.stats(x) if "power" in x.card else (0, 0)
    v = p * 2 + t + len(g.keywords(x)) + (3 if x.slot in ("lieutenant", "warden") else 5 if x.slot in ("chief", "icon") else 0)
    if x.slot in ("relic1", "relic2"):
        v += 8                                           # a Relic is gone for good
    if x.slot and _whole(g, x.owner):
        v += 25                                          # the piece that breaks the Stand
    if x.token:
        v -= 1
    return v


def _prize_all(g, pid, kit=False):
    return sum(_prize(g, x) for x in g.mine(pid) if g.is_surv(x) or (kit and x.kind in ("Gear", "Rig")))


def _left(g, x):
    """Damage x can still take before it falls."""
    return g.stats(x)[1] - x.damage + max(0, kwn(g.keywords(x), "Hardened") - x.hard_used)


def _falls(g, x, n):
    return n >= _left(g, x) and not (g.has(x, "Rooted") and not x.rooted_used)


def _meets(g, x):
    """Who x is trading blows with in this fight."""
    if x.attacking:
        return [b for b in g.board if b.blocking == x.uid]
    if x.blocking is not None and g.perm(x.blocking) is not None:
        return [g.perm(x.blocking)]
    return []


def _shot(g, pid, x, n):
    """What n damage on x is worth now, counting the blows it is about to take."""
    hit = sum(g.blow(y) for y in _meets(g, x)) if g.phase == "fight" else 0
    if _falls(g, x, hit):
        return 0.1                                       # it falls anyway
    if _falls(g, x, n + hit):
        return 3 + _prize(g, x) / 3.0
    return 0.3


def _swing_of(g, x, pa, pb):
    """What a boost (or a drain) on x changes in the fight under way: someone saved, someone felled, or damage that gets through."""
    if not (x.attacking or x.blocking is not None):
        return 0
    other = 1 - x.ctrl
    p = g.blow(x)
    met = _meets(g, x)
    if not met:
        if not x.attacking or not any(b.blocking is not None for b in g.board) and g.turn != x.ctrl:
            return 0
        more = max(0, p + pa) - p
        life = g.p[other].life
        if x.at is not None:                             # it goes for an Icon: what counts is whether that falls
            t = g.perm(x.at)
            if t is None:
                return 0
            out = sum(g.blow(y) for y in g.board if y.attacking and y.at == x.at and not _meets(g, y))
            was, now = _falls(g, t, out), _falls(g, t, out + (more if pa > 0 else -more))
            return (_prize(g, t) if now and not was else 0) if pa > 0 else (_prize(g, t) if was and not now else 0)
        out = sum(g.blow(y) for y in g.board if y.attacking and y.at is None and not _meets(g, y))
        return (60 if out < life <= out + more else more * 0.8) if pa > 0 else ((60 if out + more < life <= out else -more * 0.8))
    hit = sum(g.blow(y) for y in met)
    saved = _falls(g, x, hit) and hit < _left(g, x) + pb
    y = met[0]
    fells = not _falls(g, y, p) and _falls(g, y, max(0, p + pa))
    spared = _falls(g, y, p) and not _falls(g, y, max(0, p + pa))
    if pa < 0:
        return 3 + _prize(g, y) / 3.0 if spared else 0
    return (3 + _prize(g, x) / 3.0 if saved else 0) + (3 + _prize(g, y) / 3.0 if fells else 0)


def _coming(g, pid):
    """Damage on its way to pid in this fight: attackers nobody has blocked."""
    return sum(g.blow(x) for x in g.board if x.attacking and x.at is None and x.ctrl != pid and not any(b.blocking == x.uid for b in g.board))


def _ability_use(g, pid, o):
    """Using an ability while a fight is on."""
    e = o.get("effect") or {}
    if _own_goal(g, pid, e) or PEEK_HOME and _peeks(e):
        return 0
    if not plans(g, pid):
        return 4
    do, a = e.get("do"), e.get("args") or []
    worth = _priced(g, pid, o)
    if worth is not None:
        return worth or 0
    if do == "text" and C.more_line(" ".join(a))[0]:
        return _line_ability(g, pid, " ".join(a))
    if do == "damage":
        n = int(a[0])
        return max([_shot(g, pid, x, n) for x in g.survivors(1 - pid) if len(a) < 2 or a[1] != "attacker" or x.attacking] + [1.5 if len(a) < 2 or a[1] == "any" else 0])
    x = g.perm(o["uid"])
    if g.turn != pid and g.is_surv(x) and not any(b.blocking is not None for b in g.board) and g.stats(x)[1] > 1 and do in ("dig", "text"):
        return 0                                         # it may be wanted as a blocker first
    if do == "purge":
        return 4 if g.p[pid].rads else 0
    if do == "heal":
        return 4 if any(x.damage for x in g.survivors(pid)) else 0
    if do == "text":
        t = " ".join(a)
        return 0 if any(C.TEXT[k].match(t) for k in ("sac_use", "echo_next")) else 1
    return 0 if o.get("paid") and g.turn == pid else 2


def _crew_to_block(g, pid, o):
    """Crewing a Rig as we are attacked: when its body is the better blocker."""
    if g.turn == pid:
        return 0
    rig, team = g.perm(o["uid"]), [g.perm(u) for u in o["value"][2]]
    if not plans(g, pid):
        return 3 if len(team) == 1 and int(rig.card["toughness"]) > g.stats(team[0])[1] else 0
    p, t = g.stats(rig)
    ups = sorted((y for y in g.board if y.attacking), key=lambda y: -g.blow(y))
    if len(ups) < 1 or t <= max(g.stats(x)[1] for x in team):
        return 0
    best = max(((4 if p >= _left(g, y) else 0) + (4 if t > g.blow(y) else 0)) for y in ups)
    return best - 2 * (len(team) - 1)


def _aim(g, pid, d):
    """Pick the target that changes the most. Our own side is never picked for harm while there is another choice."""
    opts = d["options"]
    e = opts[0].get("effect") or {}
    do, a = e.get("do", ""), e.get("args") or []
    opp = 1 - pid
    drain = do in ("pump", "buff") and a and a[0].startswith("-")
    best, bi = None, 0
    for i, o in enumerate(opts):
        kind, ref = o["value"] if isinstance(o["value"], tuple) else ("perm", o["value"])
        if kind == "player":
            s = (1.5 if ref == opp else -50) if do in ("damage", "rads") else (5 if ref == pid else -50)
            if do == "damage" and ref == opp:
                n = int(a[0])
                s = 100 if g.p[opp].life <= n else 40 if _whole(g, opp) and g.p[opp].life - n < 20 else s
        else:
            x = g.perm(ref)
            own = x.ctrl == pid
            if do in GOOD_ON_OWN and not drain:
                if not own:
                    s = -50
                elif do == "pump":
                    pa, pb = _pair(a[0])
                    s = 20 * _swing_of(g, x, pa, pb) + _val(g, x) / 100.0 + (1 if x.attacking or x.blocking is not None else 0)
                else:
                    s = _val(g, x) + (4 if do == "heal" and x.damage else 0) + (6 if x.slot == "chief" and do == "buff" else 0)
            elif drain:
                s = -50 if own else 1 + _swing_of(g, x, *_pair(a[0]))
            elif do == "rustfrom":
                s = (10 + x.rust + (8 if x.slot in ("relic1", "relic2") else 0)) if own else -10
            elif do == "unblock":
                s = g.blow(x) + (6 if x.slot == "chief" else 0) + (0 if any(_can_block(g, b, x) for b in g.survivors(opp) if not b.tapped) else -20)
            elif do == "hurry":
                s = g.blow(x) + (12 if g.weary(x) and not x.tapped else 0) - (30 if x.tapped else 0) if own else -50
            elif do in ("copy", "wake"):
                s = _prize(g, x) if own else -50
            elif own:
                s = -50 - _prize(g, x)
            elif do == "damage":
                s = _shot(g, pid, x, int(a[0]))
            elif do == "jam":
                n, cap = int(a[0]), C.RULES["seize_at"].get(x.kind, 3)
                s = (6 if x.slot in ("relic1", "relic2") else 3 if x.att is not None or x.kind == "Rig" else 1) + (5 if x.rust < cap <= x.rust + n else 0) + (12 if _whole(g, opp) and x.slot in ("relic1", "relic2") else 0)
            elif do == "tapx" and g.phase == "fight":
                s = 2 * g.stats(x)[0] + _val(g, x) / 10.0 if x.attacking and not _meets(g, x) else _val(g, x) / 10.0
            else:
                s = _prize(g, x) + (5 if x.attacking else 0)
            if SEE_ROOTED and do in ("tapx", "bounce") and not own and g.has(x, "Rooted"):
                s = 0                                    # it will not be moved
            elif SEE_SPENT and do == "tapx" and not own and x.tapped and not x.attacking:
                s = _prize(g, x) / 4.0 if "lock" in a and not x.lock else 0.01      # spent already: all that's left is to keep it so
        if o.get("shield") and s > 0:
            s = s / 20.0                                 # it would only be cancelled
        if best is None or s > best:
            best, bi = s, i
    return bi


def _movable(g, opp):
    """Their survivors that a card of ours can spend or send home: not the Rooted."""
    return [x for x in g.survivors(opp) if not (SEE_ROOTED and g.has(x, "Rooted"))]


SEE_SPENT = True                                         # False: Quarantine Officer spent Mags, who was spent already, with Doc ready to block (0.4.30 by hand, chapter seven)
SEE_ROOTED = True                                        # False: Halt, Stun Baton and the like went on somebody Rooted, 167 times in 160 games against Weirborn (0.4.26 by hand)
NEAR = True
SMALL = 7                                                # a card worth less than this is not worth a Stockpile shot: a 2/2 is 6
CLEAR_FIRST = True                                       # False: their blockers were spent before a fight nobody then went to (0.4.18)
COUNT_TOGETHER = True                                    # False: a fight planned without what they add to one another (0.4.17)
REBLOCK = True                                           # False: a win was counted where better blocks would have held (0.4.17)
COUNT_RIGS = True                                        # False: a parked Rig was left out of what can come back at us (0.4.18)
COUNT_SPARED = True                                      # False: it counted on us losing whoever could be traded, and left itself open when we kept them (0.4.20 by hand)
STAND_THROW = True                                       # False: my Citadel was Standing, The Sealed would lose at the start of my turn, and they held the line (0.4.30 by hand, chapter seven)
LAST_THROW = True                                        # False: the rival of 0.4.17, for the tables
COUNT_DRAIN = True                                       # False: it sat behind its wall while a drain took 4 Life a turn (0.4.23 by hand, The Sealed against The Choir)
HURRY = {"dmg": 1.5, "loss": 0.5, "back": 0.5, "later": 0.8}
WEIGH = {"thick": {"dmg": 1.2, "low": 6.0, "loss": 1.05, "back": 0.35, "backlow": 5.0, "later": 0.1}}


def _can_block(g, b, a):
    return g.can_block(b, a)


def _drain(g, pid):
    """How pressed this side is by Life it loses outside fights: 0 not at all, 1 when three or four more rounds like the last three would finish it."""
    me = g.p[pid]
    lost = sum(n for t, n in me.bled if t > g.turn_no - 6) / 3.0
    return min(1.0, 3.5 * lost / max(1, me.life)) if lost >= 1 else 0.0


def _clash(g, atk, blk, life, reck, F, guard=0):
    """How a sensible defender would block, and what comes of it. F holds each card's (power, damage it can take, prize, rooted).
    Returns damage through, attackers lost, blockers lost, the Chief's part of the damage."""
    free, pairs, through = list(blk), {}, []
    for a in atk:
        ap, al = F[a.uid][0], F[a.uid][1]
        best, pick = 0, None
        for b in free:
            if not F["can"][(b.uid, a.uid)]:
                continue
            bp, bl = F[b.uid][0], F[b.uid][1]
            kills, lives = bp >= al, bl > ap
            s = 10 if kills and lives else 6 if lives else 5 if kills and F[b.uid][2] <= F[a.uid][2] else 0
            if s and not kills and not ap:
                s = 0
            if s:
                s -= F[b.uid][2] / 100.0
            if s > best:
                best, pick = s, b
        if pick is not None:
            pairs[a.uid] = pick
            free.remove(pick)
        else:
            through.append(a)
    total = sum(F[a.uid][0] for a in through)
    floor = life - guard                                 # below this the defender throws bodies in the way
    for a in sorted(through, key=lambda a: -F[a.uid][0]):
        if total < floor and not (a.slot == "chief" and reck + F[a.uid][0] >= 15):
            break
        b = min((b for b in free if F["can"][(b.uid, a.uid)]), key=lambda b: F[b.uid][2], default=None)
        if b is not None:
            pairs[a.uid] = b
            free.remove(b)
            through.remove(a)
            total -= F[a.uid][0]
    if REBLOCK and total >= life > 0:                    # good trades would lose them the game: whoever can, stands in front of the biggest instead
        held = _stand([(a, F[a.uid][0]) for a in atk], blk, lambda b, a: F["can"][(b.uid, a.uid)])
        left = sum(F[a.uid][0] for a in atk if a.uid not in held)
        if left < life:
            pairs, total, through = held, left, [a for a in atk if a.uid not in held]
    lost_a, lost_b = [], []
    for a in atk:
        b = pairs.get(a.uid)
        if b is not None:
            if F[b.uid][0] >= F[a.uid][1] and not F[a.uid][3]:
                lost_a.append(a)
            if F[a.uid][0] >= F[b.uid][1] and not F[b.uid][3]:
                lost_b.append(b)
    chief = sum(F[a.uid][0] for a in through if a.slot == "chief")
    return total, lost_a, lost_b, chief, through


def _plan_fight(g, pid, opts):
    where = {o["value"]: i for i, o in enumerate(opts)}
    send = _best_fight(g, pid, [g.perm(o["value"]) for o in opts])[0]
    g.icon_plan = (g.turn_no, _BEST_AT.get("at", frozenset()))
    return sorted(where[x.uid] for x in send)


GO_FOR_ICONS = True
_BEST_AT = {}                                            # who goes for the Icon in the fight _best_fight chose last


def _near_whole(g, pid):
    """How near this side's Citadel is to Standing, counting only what stays on the table: 1 whole, less for each piece still to come, 0 when it is far off or a piece is lost for good."""
    r, me = C.RULES["citadel_stands"], g.p[pid]
    held = {x.slot for x in g.mine(pid) if x.slot and x.owner == pid}
    want = [k for k, need in (("chief", r["chief_in_play"]), ("lieutenant", r["lieutenant_in_play"]), ("warden", r["warden_in_play"]), ("icon", r["icon_in_play"]),
                              ("relic1", r["both_own_relics"]), ("relic2", r["both_own_relics"]), ("gate", r["gate_and_well"]), ("well", r["gate_and_well"])) if need]
    gone = [k for k in want if k not in held]
    if any(k not in me.cit or me.cit[k]["state"] in ("lost", "spent") or (me.cit[k]["state"] == "play" and me.cit[k]["id"] in me.discard) for k in gone if k not in ("gate", "well")):
        return 0
    return {0: 1.0, 1: 0.6, 2: 0.3}.get(len(gone), 0)


def _icon_gangs(g, pid, mine, most, F):
    """For each Icon over there: the smallest crews that bring it down however they block. [(Icon, who goes)]"""
    opp = 1 - pid
    if not GO_FOR_ICONS or not mine:
        return []
    walls = [b for b in g.survivors(opp) if not b.tapped]
    can = lambda b, a: F["can"][(b.uid, a.uid)]
    cap = int(C.RULES["attack_icon"].get("most", 0) or 0)
    most = min(most, cap) if cap else most
    out = []
    for t in g.icons(opp):
        need = _left(g, t)
        stop = [b for b in walls if b is not t]          # one it blocks itself hits it all the same
        sure = lambda gang: _least([(x, F[x.uid][0]) for x in gang], stop, can) >= need
        by = sorted(mine, key=lambda x: (x.slot == "chief", any(can(b, x) for b in walls), -F[x.uid][0]))
        gang = next((by[:n] for n in range(1, min(most, len(by)) + 1) if sure(by[:n])), None)
        if gang is None:
            by = sorted(mine, key=lambda x: -F[x.uid][0])
            gang = next((by[:n] for n in range(1, min(most, len(by)) + 1) if sure(by[:n])), None)
        if gang is None:
            continue
        for x in sorted(gang, key=lambda x: -F[x.uid][2]):       # nobody goes who isn't needed, the dearest first
            less = [y for y in gang if y is not x]
            if sure(less):
                gang = less
        out.append((t, gang))
    return out


def _goes_for_it(g, pid, d):
    """The Icon question: those the plan chose, if they still bring it down between them, or anybody at all when it Stands and we lose by waiting."""
    opts = d["options"]
    t = g.perm(opts[0]["icon"])
    turn, plan = getattr(g, "icon_plan", (None, frozenset()))
    if turn != g.turn_no or not plan:
        return []
    return [i for i, o in enumerate(opts) if o["value"] in plan] if t is not None else []


def _icon_hits(g, pid, opts):
    """Whom our Icon strikes back at: the dearest it can bring down, or else the dearest."""
    n = g.blow(g.perm(g.perm(opts[0]["value"]).at))
    return max(range(len(opts)), key=lambda i: (_falls(g, g.perm(opts[i]["value"]), n), _prize(g, g.perm(opts[i]["value"]))))


# ---------- nothing left to lose (GEM-698) ----------
_NO_ANSWER = ("rads", "purge", "jam", "draw", "debt", "counter", "dig", "shard", "keys", "scrounge", "loose", "pump", "untap", "gain_life")


def _stand(hits, walls, can):
    """{attacker's uid: who stands in front of it}, so that the least gets past: each stops one, and the big ones are stopped first when somebody can reach them."""
    held = {}

    def stand(a, seen):
        for b in walls:
            if b.uid not in seen and can(b, a):
                seen.add(b.uid)
                if b.uid not in held or stand(held[b.uid], seen):
                    held[b.uid] = a
                    return True
        return False

    for a, _ in sorted(hits, key=lambda t: -t[1]):
        stand(a, set())
    return {a.uid: next(b for b in walls if b.uid == w) for w, a in held.items()}


def _least(hits, walls, can):
    """The least that gets past, however these walls stand."""
    held = _stand(hits, walls, can)
    return sum(n for a, n in hits if a.uid not in held)


def _answers(g, pid):
    """What we could still do on their turn with what is ready now: (Life we could gain, how many of theirs we could stop). None: nobody could attack at all."""
    me = g.p[pid]
    life = n = 0
    held = [(g.cards[i], False) for i in me.hand] + [(g.cards[v["id"]], True) for v in me.vault if not v["used"]]
    for c, vault in held:
        if c["kind"] != "Tactic" and not kwn(c["keywords"], "Ambush") or c.get("blank") or any(e["do"] == "counter" for e in c["effects"]):
            continue
        if vault:
            if me.keys < g.key_cost(pid, c) or g.stockpile_shut(pid):
                continue
        elif g.plan_payment(pid, c["cost"], g.cost_of(pid, c, None)[0], card=c) is None and not 0 < (g.shard_cost(pid, c) or 0) <= me.shards:
            continue
        for e in c["effects"]:
            if e["do"] == "text" and C.TEXT["no_attacks"].match(" ".join(e["args"])):
                return None
            if e["do"] == "gain_life":
                life += int(e["args"][0])
        n += c["kind"] != "Tactic" or any(e["do"] not in _NO_ANSWER for e in c["effects"])
    for x in g.mine(pid):
        if not x.tapped and not g.seized(x) and any(u["effect"]["do"] in ("tapx", "damage", "bounce", "destroy", "steal") for u in x.card.get("uses", [])):
            n += 1
    return life, n


def _doomed(g, pid, extra=0):
    """True when this side loses on their next swing however it blocks, if everybody stays home. It counts only what is on the table and in our own
    hand, and gives us the benefit of every doubt: extra bodies about to be cast, a Rig that could be worked, each answer we could still pay for."""
    opp = 1 - pid
    me, more = g.p[pid], g.push_ahead(opp)
    foes = [x for x in g.survivors(opp) if x.kind != "Rig" and not (x.lock and x.tapped)]
    each = g.gate_tax(opp)
    if each:                                             # they pay for each one they send
        foes = sorted(foes, key=lambda x: -g.blow(x))[:sum(1 for x in g.mine(opp) if x.kind == "Site") // each]
    foes = [x for x in foes if g.blow(x) + more > 0]
    blow = g.charge(foes, later=True)
    hits = [(x, blow[x.uid]) for x in foes if blow[x.uid] > 0]
    if not hits or sum(n for _, n in hits) < me.life and me.reck < 15 - max(n for _, n in hits) and me.rads + sum(_glow(g, x) for x in foes) < 10:
        return False
    can = _answers(g, pid)
    if can is None:
        return False
    life, stops = can
    stops += extra + sum(1 for x in g.mine(pid) if x.kind == "Rig" and not x.crewed and not g.seized(x))
    walls = [x for x in g.survivors(pid) if not x.tapped and x.kind != "Rig"]
    stand = lambda b, a: _can_block(g, b, a)
    left = sorted(hits, key=lambda t: -t[1])[stops:]
    if _least(left, walls, stand) >= me.life + life:
        return True
    if stops:
        return False
    if any(x.slot == "chief" and x.owner == opp and me.reck + n >= 15 and not any(stand(b, x) for b in walls) for x, n in hits):
        return True
    irr = [(x, _glow(g, x)) for x, _ in hits]
    return me.rads + _least([t for t in irr if t[1]], walls, stand) >= 10 and not g.lines_of(pid, "cellar")


def _shouts(g, xs):
    """Does anybody here add to a fight by going: Garrick's +1 for everybody, a banner, a tower that likes a lone rider."""
    for x in xs:
        for y in [x] + [q for q in g.board if q.att == x.uid]:
            for e in y.card["effects"]:
                if e["on"] == "attack" and (e["do"] == "pump" or e["do"] == "text" and C.TEXT["counter_self"].match(" ".join(e["args"]))) \
                        or e["do"] == "text" and C.TEXT["lead_buff"].match(" ".join(e["args"])):
                    return True
    return bool(xs) and any(e["on"] == "ally_alone" for y in g.mine(xs[0].ctrl) for e in y.card["effects"])


def _together(g, xs, F, later=False):
    """F for exactly these going together, with what they add to one another. (0.4.18: the rival planned its fights without it, so Raiders sat on won games.)"""
    hit, out = g.charge(xs, later), dict(F)
    more = {x.uid: 0 for x in xs}
    for x in xs:
        for y in [x] + [q for q in g.board if q.att == x.uid and not g.seized(q)]:
            for e in y.card["effects"]:
                if e["on"] == "attack" and e["do"] == "pump":
                    for z in (xs if len(e["args"]) > 1 and e["args"][1] == "all_own" else [x]):
                        more[z.uid] += _pair(e["args"][0])[1]
    for x in xs:
        out[x.uid] = (hit[x.uid], F[x.uid][1] + more[x.uid]) + F[x.uid][2:]
    return out


def _sure(g, pid, mine, most):
    """Somebody to send who wins this turn however they block, a Rig put to work at the last moment included: the list, or None."""
    foe = g.p[1 - pid]
    walls = [b for b in g.survivors(1 - pid) if not b.tapped] + [r for r in g.mine(1 - pid) if r.kind == "Rig" and not r.crewed and not r.tapped and not g.seized(r)]
    can = lambda b, a: _can_block(g, b, a)
    first = _all_in(g, mine, most)[0]
    for send in (first, [x for x in mine if not any(can(b, x) for b in walls)][:most]):
        if send:
            hit = g.charge(send)
            head = next((x for x in send if x.slot == "chief" and x.owner == pid), None)
            if _least([(x, hit[x.uid]) for x in send], walls, can) >= foe.life or (head is not None and foe.reck + hit[head.uid] >= 15 and not any(can(b, head) for b in walls)):
                return send
    return None


def _glow(g, x):
    """The Rads this one's hit would give, less what the other side's Gear takes off."""
    n = kwn(g.keywords(x), "Irradiate")
    return max(0, n - sum(k for _, k in g.rads_less(1 - x.ctrl))) if n else 0


def _all_in(g, mine, most):
    """Everybody goes: (who, how good). When the gate tax won't let them all through, the hardest to stop go first."""
    foe = 1 - mine[0].ctrl
    walls = [b for b in g.survivors(foe) if not b.tapped]
    hit = lambda x: g.blow(x)
    send = sorted(mine, key=lambda x: (any(_can_block(g, b, x) for b in walls), -hit(x)))[:most]
    blow = g.charge(send)
    return send, 10.0 * _least([(x, blow[x.uid]) for x in send], walls, lambda b, a: _can_block(g, b, a)) + sum(blow.values())


def _cleared(g, pid, them):
    """How much better our fight gets with these of theirs spent first. 0 when we would send nobody even then.
    (0.4.18 by hand: The Choir opened Riot Foam, spent all six of mine, and held the line.)"""
    ready = [x for x in g.mine(pid) if g.attack_ok(x)]
    if not ready or not them or not any(o.get("tag") == "fight" for o in g.pending["options"]):
        return 0                                         # nobody to send, nobody in the way, or the fight is behind us
    now = _best_fight(g, pid, ready)[1]
    was = [(x, x.tapped) for x in them]
    try:
        for x in them:
            x.tapped = True
        send, then = _best_fight(g, pid, ready)
    finally:
        for x, t in was:
            x.tapped = t
    return then - now if send else 0


def _crew_pays(g, pid, o):
    """Crew a Rig on our own turn only when the fight we would then pick sends it, and is a better one than we have without it.
    (0.4.15 by hand: the rival crewed two Rigs, sent nobody, and had spent two blockers on it.)"""
    if "fight" not in {q["tag"] for q in g.pending["options"]}:
        return False
    ready = lambda: [x for x in g.mine(pid) if g.attack_ok(x)]
    rig, team = g.perm(o["uid"]), [g.perm(u) for u in o["value"][2]]
    now = _best_fight(g, pid, ready())[1]
    was = [(x, x.tapped) for x in team]
    try:
        rig.crewed = True
        for x in team:
            x.tapped = True
        send, then = _best_fight(g, pid, ready())
    finally:
        rig.crewed = False
        for x, t in was:
            x.tapped = t
    return rig in send and then > now + 0.5


COUNT_OWN_TOLL = True


# 0.4.33 by hand, on Master: at 1 Life, with my flyer about to finish them, Collectors sent all twelve at my Icon and not one at me.
# An Icon brought down is worth something next turn. With no next turn it's worth nothing.
ICON_IN_TIME = True


def _best_fight(g, pid, mine, purse=None):
    """Try sending different crews, and keep the one that leaves us best off after their blocks and their swing back: (who goes, how good).
    purse: how many resources there will be for a gate tax (None: whatever is ready now)."""
    opp = 1 - pid
    me, foe = g.p[pid], g.p[opp]
    theirs = g.survivors(opp)
    home = [x for x in g.survivors(pid) if not x.tapped and x.kind != "Rig"]       # a Rig's crew stands down at end of turn
    F = {"can": {}}
    for x in theirs + home + mine:
        F[x.uid] = (g.blow(x), _left(g, x), _prize(g, x), g.has(x, "Rooted") and not x.rooted_used)
    for b in theirs:
        for a in mine:
            F["can"][(b.uid, a.uid)] = _can_block(g, b, a)
    for b in home:
        for a in theirs:
            F["can"][(b.uid, a.uid)] = _can_block(g, b, a)
    blockers = [b for b in theirs if not b.tapped]
    W = WEIGH.get(brain_of(g, pid), WEIGH["thick"])
    haste = _drain(g, pid) if COUNT_DRAIN and mine else 0
    if haste:                                            # time is on their side: a fight now is worth more, and what it costs matters less
        W = dict(W, dmg=W["dmg"] * (1 + HURRY["dmg"] * haste), **{k: W[k] * (1 - HURRY[k] * haste) for k in ("loss", "back", "later")})
    order = lambda xs: sorted(xs, key=lambda a: (a.slot != "chief", -F[a.uid][0]))
    each = g.gate_tax(pid)
    most = len(mine)
    if each:                                             # the gate tax: no use planning for more than we can pay for
        most = min(most, (len(g.sources(pid)) if purse is None else purse) // each)
    irr = {x.uid: _glow(g, x) for x in mine}
    whole_us, whole_them = _whole(g, pid), _whole(g, opp)
    ours, back = g.push(pid), g.push_ahead(opp)          # The Last Push: on their turn they strike harder, and our own blockers don't
    B = F
    if ours or back:
        B = dict(F)
        for x in home:
            B[x.uid] = (max(0, F[x.uid][0] - ours),) + F[x.uid][1:]
        for x in theirs:
            B[x.uid] = (F[x.uid][0] + back,) + F[x.uid][1:]
    parked = []                                          # (0.4.19 by hand: The Sealed sent all eleven at 30 Life, and two Rigs it had not counted came back with the rest)
    if COUNT_RIGS and mine:
        for r in g.mine(opp):
            if r.kind == "Rig" and not r.crewed and not g.seized(r):
                n = g.blow(r) + back
                if n > 0:
                    B = dict(B) if B is F else B
                    B[r.uid] = (n, _left(g, r), _prize(g, r), False)
                    F[r.uid] = (n - back,) + B[r.uid][1:]
                    for b in home:
                        F["can"][(b.uid, r.uid)] = _can_block(g, b, r)
                    parked.append((r, g.crew_need(r), n))
    back_all = [x for x in theirs if B[x.uid][0] > 0]
    gates, fixed = {}, 0                                 # our own toll on their way back: one that holds only while its keeper is ready is gone if the keeper goes (0.4.27)
    if COUNT_OWN_TOLL and mine:
        for k in ("attack_tax", "gate_tax2", "gate_ready"):
            for y, m in g.lines_of(pid, k):
                if k == "gate_ready" and g.ways >= 26:
                    if not y.tapped:
                        gates[y.uid] = gates.get(y.uid, 0) + int(m.group(1))
                else:
                    fixed += int(m.group(1))
    purse_back = sum(1 for x in g.mine(opp) if x.kind == "Site") + 1 if gates else 0
    loud, loud_back = COUNT_TOGETHER and _shouts(g, mine), COUNT_TOGETHER and _shouts(g, back_all)
    _BEST_AT["at"] = frozenset()
    if COUNT_TOGETHER and mine and most:
        win = _sure(g, pid, mine, most)
        if win:
            return win, 2000.0
    seen, breaks = {}, set()                             # breaks: the crews that knock a whole Citadel down

    def score(send, icon=None, gang=frozenset()):
        """icon, gang: those of them who go for this Icon, and bring it down."""
        key = frozenset(x.uid for x in send)
        if key in seen and icon is None:
            return seen[key]
        F1 = _together(g, send, F) if loud and send else F
        dmg, lost_a, lost_b, chief, through = _clash(g, order(send), blockers, foe.life, foe.reck, F1, 0)
        if icon is not None:
            there = [a for a in through if a.uid in gang]
            through = [a for a in through if a.uid not in gang]
            dmg, chief = sum(F1[a.uid][0] for a in through), sum(F1[a.uid][0] for a in through if a.slot == "chief")
            struck = max((a for a in there if g.blow(icon) >= F1[a.uid][1] and not F1[a.uid][3]), key=lambda a: F1[a.uid][2], default=None)
            lost_a = lost_a + ([struck] if struck is not None else [])
            if not (g.has(icon, "Rooted") and not icon.rooted_used):
                lost_b = [b for b in lost_b if b is not icon] + [icon]
                if icon.uid not in F:
                    F[icon.uid] = (g.blow(icon), _left(g, icon), _prize(g, icon), False)
                near = 0 if whole_them else 30 * _near_whole(g, opp)      # it never comes back, and nothing Stands without it
            else:
                if icon in lost_b:
                    lost_b.remove(icon)
                near = 60 if whole_them and not foe.standing else 8 * _near_whole(g, opp)       # Rooted: this time it holds on, and next time it can't
        rads = sum(irr[a.uid] for a in through)
        s = near if icon is not None else 0.0
        if send and (dmg >= foe.life or foe.reck + chief >= 15 or (foe.rads + rads >= 10 and not g.lines_of(opp, "cellar"))):
            s += 1000
        s += dmg * (W["dmg"] + W["low"] / max(4, foe.life)) + rads * 2.0
        s += sum(F[b.uid][2] for b in lost_b) - W["loss"] * sum(F[a.uid][2] for a in lost_a)
        if foe.reck < 3 and me.cit.get("icon"):          # the Chief must draw blood before our Citadel can Stand
            s += 1.5 * min(3 - foe.reck, chief)
        if whole_them:                                   # a Stand breaks when they drop under 20 Life or reach 5 Rads, or lose an officer
            broken = foe.life - dmg < 20 or foe.rads + rads >= 5 or any(b.slot for b in lost_b)
            if broken and icon is None:
                breaks.add(key)
            s += (400 if foe.standing else 80) if broken else dmg * (6 if foe.standing else 2)
        dead = {x.uid for x in lost_a} | {x.uid for x in lost_b}
        stay = [x for x in home if x.uid not in key]
        swing = order([x for x in back_all if x.uid not in dead])
        if parked and swing:                             # somebody weaker works each Rig, and it goes in their place
            for r, need, n in parked:
                hand = min((x for x in swing if x.kind != "Rig" and need <= B[x.uid][0] < n), key=lambda x: B[x.uid][0], default=None)
                if hand is not None:
                    swing = [x for x in swing if x is not hand] + [r]
                elif foe.hand:                           # or somebody new, who couldn't go anyway
                    swing = swing + [r]
            swing = sorted(swing, key=lambda a: (a.slot != "chief", -B[a.uid][0]))
        toll = fixed + sum(t for u, t in gates.items() if u not in key) if purse_back else 0
        if toll:                                         # they come back only as many as can pay
            swing = swing[:purse_back // toll]
        need = 20 if whole_us else 0
        hurt, bl, al, _, _ = _clash(g, swing, stay, me.life - need, me.reck, _together(g, swing, B, True) if loud_back and swing else B, 0)
        if COUNT_SPARED and send and s < 900 and hurt < me.life and lost_b:         # we choose who dies in a block: what if we keep all of them?
            every = sorted(swing + [x for x in lost_b if B[x.uid][0] > 0], key=lambda a: (a.slot != "chief", -B[a.uid][0]))
            most_hurt = _clash(g, every, stay, me.life - need, me.reck, _together(g, every, B, True) if loud_back else B, 0)[0]
            if most_hurt >= me.life:
                hurt = most_hurt
        if hurt >= me.life:
            s -= 60 if foe.standing else 300
        else:
            s -= hurt * (W["back"] + W["backlow"] / max(3, me.life - hurt))
            if whole_us and me.life - hurt < 20:
                s -= 60
        s -= W["later"] * (sum(F[b.uid][2] for b in al) - sum(F[a.uid][2] for a in bl)) if hurt < me.life else 0
        if icon is None:
            seen[key] = s
        return s

    best, bs = [], score([])
    lost = mine and most and LAST_THROW and _doomed(g, pid)
    if not mine and LAST_THROW and _doomed(g, pid):
        return best, 0.0
    starts = [list(mine)[:most] if most < len(mine) else list(mine), [a for a in mine if not any(F["can"][(b.uid, a.uid)] for b in blockers)][:most], []]
    if most < len(mine):
        starts[0] = sorted(mine, key=lambda x: -F[x.uid][0])[:most]
    for cur in starts:
        cs = score(cur) if len(cur) <= most else -1e9
        for _ in range(12):                              # one change at a time while it helps
            top, ts = None, cs
            for x in mine:
                nxt = [y for y in cur if y is not x] if x in cur else (cur + [x] if len(cur) < most else None)
                if nxt is None:
                    continue
                v = score(nxt)
                if v > ts + 1e-9:
                    top, ts = nxt, v
            if top is None:
                break
            cur, cs = top, ts
        if cs > bs + 1e-9:
            best, bs = cur, cs
    at, gangs = frozenset(), _icon_gangs(g, pid, mine, most, F) if bs < 900 else []
    for t, gang in gangs:                                # and what if some of them bring the Icon down instead, alone or with the rest at the player
        who = frozenset(x.uid for x in gang)
        others = [x for x in mine if x.uid not in who]
        for more in ([], [x for x in best if x.uid not in who], [a for a in others if not any(F["can"][(b.uid, a.uid)] for b in blockers)]):
            cur = (list(gang) + more)[:most]
            v = score(cur, t, who)
            if v > bs + 1e-9 and (v > -150 or foe.standing or not ICON_IN_TIME):
                best, bs, at = cur, v, who
    _BEST_AT["at"] = at
    if STAND_THROW and foe.standing and whole_them and mine and most and not at and frozenset(x.uid for x in best) not in breaks:
        send, much = _all_in(g, mine, most)              # it still Stands after our best fight, and then we have lost: everybody goes, at the Icon if Life is out of reach
        t = min(g.icons(opp), key=lambda x: _left(g, x), default=None)
        hits = sum(F[x.uid][0] for x in send)
        if GO_FOR_ICONS and t is not None and hits >= _left(g, t) and hits <= foe.life - 20:
            _BEST_AT["at"] = frozenset(x.uid for x in send)
        return send, max(much, 1.0)
    if at and bs >= -150 and foe.standing:               # the Stand is broken: that is worth more than a last throw
        return best, bs
    if lost and bs < (900 if LAST_THROW != "model" else -150):                                # staying home loses for sure and nothing we send wins for sure: everybody goes, and they must stop us
        _BEST_AT["at"] = frozenset()
        return _all_in(g, mine, most)
    return best, bs


# 0.4.29 by hand, on Master: at 24 Life and again at 16, The Changed let a Terrace Titan through for 8 with twenty people idle, ten of them 3/1 weeds.
# How dear a point of Life is: this many, shared out over what would be left after the blow.
# Only the Master rival does it: with every side doing it The Changed, who have the most small people, go from 48 wins in 100 to 64.
CHUMP = 30


# 0.4.31 by hand, in the story: The Lens had seventeen people idle, let Old-World Steward AI by twice, and Tallow's Pry Bar took two of its Relics.
# Only the Master rival guards them: when every side does, Collectors, who live by it, go from 38 wins in 100 to 32 on the middle setting (280 games).
THIEF = True


def _theft(g, pid, a):
    """What this attacker carries off if nobody stands in its way: the worth of our best Gear, when a hit from it takes one."""
    cards = [a.card] + [x.card for x in g.board if x.att == a.uid and not g.seized(x)]
    if not THIEF or a.at is not None or not any(e["on"] == "hit" and e["do"] == "steal" and "gear" in e["args"] for c in cards for e in c["effects"]):
        return 0
    return max([_prize(g, x) + C.mv(x.card) for x in g.mine(pid) if x.kind == "Gear"] or [0])


def _plan_block(g, pid, d):
    """One question an attacker, the biggest threat first: take the good trades, and throw a body in the way only when the rest would finish us."""
    opts = d["options"]
    a = g.perm(opts[0]["attacker"])
    if opts[0]["label"].startswith("No more"):
        return _block(g, pid, d)
    me = g.p[pid]
    atk = sorted([x for x in g.board if x.attacking and x.ctrl != pid], key=lambda y: (y.slot != "chief", -g.blow(y)))
    at = atk.index(a) if a in atk else 0
    blocked = {b.blocking for b in g.board if b.blocking is not None}
    past = sum(g.blow(x) for x in atk[:at] if x.uid not in blocked and x.at is None)
    free = [b for b in g.survivors(pid) if not b.tapped and b.blocking is None]
    later = [x for x in atk[at + 1:] if x.at is None]
    unstoppable = sum(g.blow(x) for x in later if not any(_can_block(g, b, x) for b in free))
    stoppable = [g.blow(x) for x in later if any(_can_block(g, b, x) for b in free)]
    ap = g.blow(a)
    irr = _glow(g, a)
    # if we let this one by and still block as many of the rest as we can, are we finished?
    rest = sum(stoppable[len(free):])
    must = (past + ap + unstoppable + rest >= me.life or (a.slot == "chief" and me.reck + ap >= 15) or (irr and me.rads + irr >= 10)
            or (_whole(g, pid) and me.life >= 20 and me.life - past - ap - unstoppable - rest < 20))
    # 0.4.16 (Dexter by hand): nine ready to block, and it let my Chief through to 14 of 15. A small body stands in front of the
    # Chief once the hit after this one could end it, with 2 to spare for a Tactic after blocks.
    t = g.perm(a.at) if a.at is not None else None
    if t is not None:                                    # it goes for our Icon: a body in the way only when that can still save it
        gang = [x for x in atk if x.at == a.at and (x is a or x.uid not in blocked)]
        rest = sorted((g.blow(x) for x in atk[at + 1:] if x.at == a.at), reverse=True)
        out = sum(g.blow(x) for x in gang) + sum(g.blow(x) for x in atk if t.blocking == x.uid)      # one it blocks itself hits it all the same
        must = not _falls(g, t, out - ap - sum(rest[:max(0, len([b for b in free if b is not t]) - 1)])) and _falls(g, t, out)
    chump = CHUMP if brain_of(g, pid) == "master" else 0
    theft = _theft(g, pid, a) if brain_of(g, pid) == "master" and me.life > past + ap else 0
    near = NEAR and t is None and a.slot == "chief" and me.reck + 2 * ap + 2 >= 15 and len(free) >= 2
    best, bi = 0, 0
    for i, o in enumerate(opts[1:], 1):
        b = g.perm(o["value"])
        bp = g.blow(b)
        kills, lives = _falls(g, a, bp), not _falls(g, b, ap)
        s = 0
        if kills and lives:
            s = 10
        elif lives:
            s = 6
        elif kills and _prize(g, b) <= _prize(g, a):
            s = 5
        elif must:
            s = 3
        elif near and _prize(g, b) <= 9:
            s = 2
        elif chump and t is None and ap >= 4 and me.life > ap and ap * chump / float(me.life - ap) > _prize(g, b):
            s = 1                                        # the Life it saves is worth more than the body
        elif not chump and me.life <= 12 and ap >= 4 and b.token:
            s = 1
        elif theft > _prize(g, b):
            s = 1                                        # it would leave with our Gear, and that is dearer than this body
        if s:
            s -= _prize(g, b) / 100.0
        if b is t:                                       # our Icon steps up itself: that saves nothing, but it may fell one more
            s = 5 - _prize(g, a) / 100.0 if kills and not must else 0
        if t is not None and not kills and not lives and _prize(g, b) >= _prize(g, t):
            s = 0
        if b.slot == "chief" and not lives:
            s = 0.5 if must else 0
        if s > best:
            best, bi = s, i
    return bi


def play_out(g, limit=30000):
    n = 0
    while g.pending is not None and n < limit:
        g.answer(choose(g))
        n += 1
    return g


def journal(g):
    """One shorthand line a seat for the tester: who, what won it, how fast, what the table looked like."""
    w = g.over or {}
    a, b = g.p
    return "seed %s | %s (%s) v %s (%s) | win: %s | %s | turn %d | Life %d/%d Rads %d/%d Reck %d/%d Keys left %d/%d | board %d/%d | unsupported met: %d" % (
        g.seed, a.name, a.deckinfo["faction"], b.name, b.deckinfo["faction"], g.p[w["winner"]].name if w.get("winner") is not None else "nobody",
        (w.get("why") or "").split(":")[0], (g.turn_no + 1) // 2, a.life, b.life, a.rads, b.rads, a.reck, b.reck, a.keys, b.keys,
        len(g.mine(0)), len(g.mine(1)), len(g.unsupported_seen))


# ---------- the lines the table learned in 0.4.17 (GEM-691) ----------
# Counted on 0.4.25: The Sealed drew Paperwork Delay 31 times in 168 games and never once cast it. The rival spent every Site in its own turn, so an answer was a dead card.
KEEP_ANSWER = True                                             # on Master only: at every table it took The Sealed from 60 wins in 100 to 65 (560 games, the same deals)
KEEP_LINE = 9.5                                          # a card worth less than this waits: a survivor for 2 is 9, one for 3 is 10


def _price_of(g, pid, o):
    """How many Sites casting this option takes; 0 when it is paid for some other way."""
    v, c = o["value"], o["card"]
    if c["vault"] or o.get("shardcast") or o.get("slot") in ("relic1", "relic2"):
        return 0
    plan = g.plan_payment(pid, c["cost"], g.cost_of(pid, c, o.get("slot"))[0], less=v[3] if len(v) > 3 else 0, card=c)
    return len(plan) if plan is not None else len(g.sources(pid))


def _keep_an_answer(g, pid, opts, casts):
    """With a card in hand that cancels theirs, keep its price ready rather than spend the last Sites on something small."""
    if sum(1 for x in g.mine(1 - pid) if x.kind == "Site") < 4 or not g.p[1 - pid].hand:
        return casts                                     # they have nothing big to cast yet
    need = [C.mv(c) + g.cost_of(pid, c, None)[0] for c in (g.cards[i] for i in set(g.p[pid].hand)) if c["kind"] == "Tactic" and C.mv(c) <= 2 and any(e["do"] == "counter" for e in c["effects"])]
    have = len(g.sources(pid))
    if not need or min(need) > have:
        return casts
    n = min(need)
    return [(i, sc) for i, sc in casts if sc >= KEEP_LINE or not (p := _price_of(g, pid, opts[i])) or have - p >= n]


def _after_the_gate(g, pid, opts, casts):
    """A gate tax stands between us and a fight. Weigh sending one, two, three ... past it against what the same Sites would cast,
    and keep only the casts that leave the toll in hand. (0.4.16 by hand: against Warden Brigg the rival spent every Site first and never attacked.)"""
    each, have = g.gate_tax(pid), len(g.sources(pid))
    bodies = [t for t in casts if opts[t[0]]["card"]["kind"] in C.SURV_TYPES]
    if LAST_THROW and bodies and _doomed(g, pid) and not _doomed(g, pid, 1):
        return bodies                                    # one more body at home could still hold: that comes before the toll
    ready = [x for x in g.mine(pid) if g.attack_ok(x)]
    price = {}
    for i, _ in casts:
        v, c = opts[i]["value"], opts[i]["card"]
        if c["vault"] or opts[i].get("shardcast") or opts[i].get("slot") in ("relic1", "relic2"):
            price[i] = 0
        else:
            plan = g.plan_payment(pid, c["cost"], g.cost_of(pid, c, opts[i].get("slot"))[0], less=v[3] if len(v) > 3 else 0, card=c)
            price[i] = len(plan) if plan is not None else have
    worst = _best_fight(g, pid, ready, 0)[1]
    best, keep = None, 0
    for n in range(0, min(len(ready), have // each) + 1):
        send, good = _best_fight(g, pid, ready, n * each)
        if len(send) < n:
            continue                                     # it would not use them all
        left = have - n * each
        cast = max([sc for i, sc in casts if price[i] <= left] + [0])
        s = (good - worst) + 0.6 * cast
        if best is None or s > best + 1e-9:
            best, keep = s, n * each
    return [(i, sc) for i, sc in casts if price[i] == 0 or have - price[i] >= keep]


def _fits(g, pid, c):
    """Could this side ever pay for it: its own faction's card, or nobody's."""
    return set(c.get("factions") or []) <= {g.p[pid].deckinfo["faction"]} | set(g.p[pid].deckinfo.get("factions", []))


def _keep_worth(g, pid, c):
    sites = sum(1 for x in g.mine(pid) if x.kind == "Site")
    if c["kind"] == "Site":
        return 7 if sites < 5 else 1
    return (3 + C.mv(c) if C.mv(c) <= sites + 2 else 3) if _fits(g, pid, c) else 0


def _worth_adding(g, pid, opts, by):
    """An ability that adds resources is worth using only when it lets us cast something we could not: its option number, or None."""
    me = g.p[pid]
    for i in by.get("ability", []):
        e = opts[i].get("effect") or {}
        if e.get("do") != "loose" or _priced(g, pid, opts[i]) is False:
            continue
        fs = g.wanted(pid)
        f = fs[0] if e["args"][1] == "any" else next((q for q, v in g.factions.items() if v["resource"] == e["args"][1]), fs[0])
        was, uids = list(me.pool), g.uids
        try:
            g.loose(pid, int(e["args"][0]), f)
            x = g.perm(opts[i]["uid"])
            spent, x.tapped = x.tapped, True
            got = [o for o in g.castable(pid, "main") if o["tag"] == "cast" and "keys" not in o and not o.get("shardcast") and o.get("slot") not in ("relic1", "relic2")
                   and _card_score(g, pid, o) > 5]
            x.tapped = spent
        finally:
            me.pool, g.uids = was, uids
        if got:
            return i
    return None


def _own_way(g, pid, e, casts, before):
    """The story, what a Chief's own people taught them: once a game, so not before it does something."""
    me, foe, do = g.p[pid], g.p[1 - pid], e["do"]
    if do == "purge":
        return me.rads >= int(e["args"][0]) or me.life <= 12
    if do == "pump":
        return False                                     # it would have to see the fight before it's chosen
    if do == "tapx":
        return before and len(g.survivors(pid)) > 1 and any(g.stats(x)[0] >= 3 and not x.tapped for x in g.survivors(1 - pid))
    if do in ("damage", "rads"):
        return do == "damage" or foe.rads >= 3
    return True


KEEP_RELICS = True


def _sheds(g, y):
    """Gear nobody would miss."""
    return g.seized(y) or y.att is None or C.mv(y.card) <= 1 and not y.card.get("vault")     # a Stockpile card costs Keys, so it reads as 0


def _priced(g, pid, o):
    """What an ability with a price other than resources is worth: a number, False when it isn't, None when it has no such price."""
    x = g.perm(o["uid"]) if o.get("uid") is not None else None
    if x is None or o.get("tag") != "ability":
        return None
    u = x.card["uses"][o["value"][2]]
    price, me, opp = u.get("price") or {}, g.p[pid], 1 - pid
    then = sum(int(e["args"][0]) for e in u.get("then", ()) if e["do"] == "rads")
    if KEEP_RELICS and u.get("sac"):                     # Pawn Shop and Master Hobday: 0.4.32 by hand, Hobday sold every Relic they had, one a turn, for a card
        price = dict(price, gear=1)
    if not price and not then:
        return None
    own = price.get("rads", 0) + then
    rads = me.rads + own
    if (own or not RAD_SENSE) and (rads >= 7 or (_whole(g, pid) and rads >= 5)):
        return False
    e = u["effect"]
    if price.get("gear"):
        loose = [y for y in g.mine(pid) if y.kind == "Gear" and not (y.slot in ("relic1", "relic2") and (y.owner == pid or not KEEP_RELICS)) and _sheds(g, y)]
        if not loose:
            return False
    if price.get("surv"):
        return 2 if g.phase == "main" and any(y.token and _prize(g, y) < 4 for y in g.survivors(pid)) and len(g.survivors(pid)) > 2 else False
    if e["do"] == "damage":                              # Wick: shots paid for with the Rads that would kill us
        n = int(e["args"][0])
        best = max([_shot(g, pid, y, n) for y in g.survivors(opp)] + [100 if g.p[opp].life <= n else 1.5])
        return best if me.rads >= 5 or best > 3 else False
    if e["do"] == "draw":
        return 3 if len(me.deck) > 6 else False
    if e["do"] == "pump":
        a, b = _pair(e["args"][0])
        best = max([_swing_of(g, y, a, b) for y in g.survivors(pid)] + [0]) if g.phase == "fight" else 0
        return best if best >= 3 else False
    if e["do"] == "loose":
        return 0.5 if g.phase == "main" and g.turn == pid else False       # they are gone when the turn ends
    return 1


def _line_ability(g, pid, t):
    """What using one of the new "Use:" lines is worth now."""
    key, m = C.more_line(t)
    P = lambda q: g.perm(q["value"][1])
    if key is None:
        return 1
    if key == "move_rust":
        return 5 if any(P(q).ctrl == pid for q in g.aims(pid, key)) and any(y.ctrl != pid for y in g.rust_room()) else 0
    if key == "rig_wakes":
        if g.turn == pid:
            return 6 if g.phase == "main" and any(not P(q).sick for q in g.aims(pid, key)) and any(o["tag"] == "fight" for o in g.pending["options"]) else 0
        return 4 if g.phase == "fight" and not g.blocks_set else 0
    if key == "top_deck":
        sites = sum(1 for x in g.mine(pid) if x.kind == "Site")
        return 2 if g.phase == "main" and sites >= 4 else 0
    if key == "vending":
        return 3 if g.phase == "main" and len(g.p[pid].deck) > 6 else 0
    if key == "rearrange":
        return 2 if g.turn == pid and g.phase == "main" else 0
    return 1


def _new_use(g, pid, key, m, c):
    """What one of the new lines on a Tactic or a Plan is worth now."""
    opp, me, foe = 1 - pid, g.p[pid], g.p[1 - pid]
    P = lambda q: g.perm(q["value"][1])
    fight, mine_turn = g.phase == "fight", g.turn == pid
    theirs = lambda: [P(q) for q in g.aims(pid, key) if P(q).ctrl != pid]
    if key == "rad_kill":
        return max([100 if foe.rads + g.stats(x)[0] >= 10 and not g.lines_of(opp, "cellar") else 5 + _prize(g, x) / 4.0 + g.stats(x)[0] for x in theirs()] + [0])
    if key == "overload":
        return max(_overload(g, pid, n) for n in range(0, max(0, len(g.sources(pid)) - C.mv(c or {"cost": {}, "vault": False})) + 1))
    if key == "green_sky":
        n = len(g.survivors(pid))
        return 100 if foe.rads + n >= 10 and not g.lines_of(opp, "cellar") else 2 * n if n >= 2 else 0
    if key in ("unblock_mine", "unblock_attacker"):
        ups = [x for x in g.survivors(pid) if (x.attacking if fight else False) and any(_can_block(g, b, x) for b in g.survivors(opp) if not b.tapped)]
        if not mine_turn or not fight or g.blocks_set or not ups:
            return 0
        best = max(ups, key=lambda x: (x.slot == "chief" and foe.reck + g.blow(x) >= 15, g.blow(x)))
        return 100 if g.blow(best) >= foe.life or (best.slot == "chief" and foe.reck + g.blow(best) >= 15) else g.blow(best) if g.blow(best) >= 4 else 0
    if key == "all_outrider":
        return 0.1
    if key == "one_outrider":
        return 3 if g.phase == "main" and mine_turn and any(o["tag"] == "fight" for o in g.pending["options"]) else 0
    if key == "extra_fight":                             # after a fight, with people who have already swung
        gone = [x for x in g.survivors(pid) if x.tapped]
        hold = [b for b in g.survivors(opp) if not b.tapped]
        return 3 * (len(gone) - len(hold)) if g.phase == "main" and not any(o["tag"] == "fight" for o in g.pending["options"]) else 0
    if key == "ready_rig":
        return 1 if g.aims(pid, key) else 0
    if key == "add_any":
        was, uids = list(me.pool), g.uids
        try:
            g.loose(pid, C.NUMBER[m.group(1)], me.deckinfo["faction"])
            new = [o for o in g.castable(pid, "main") if "keys" not in o and o.get("slot") not in ("relic1", "relic2") and C.mv(o["card"]) >= 4 and o["card"]["kind"] in C.SURV_TYPES]
        finally:
            me.pool, g.uids = was, uids
        now = {o["card"]["id"] for o in g.pending["options"] if o.get("card") and o["tag"] == "cast"}
        return 8 if any(o["card"]["id"] not in now for o in new) else 0
    if key == "lock_attacker":
        return max([4 + _prize(g, x) / 4.0 + (40 if _coming(g, pid) >= me.life or g.blow(x) >= me.life else 0) for x in theirs()] + [0])
    if key == "lock_glowing":
        return max([5 + _prize(g, x) / 4.0 for x in theirs()] + [0])
    if key == "bring_back":
        got = sorted((C.mv(q["card"]) for q in g.aims(pid, key)), reverse=True)[:C.NUMBER[m.group(1)]]
        return 2 * sum(got) if sum(got) >= 4 else 0
    if key == "copy_surv":
        best = max([_prize(g, P(q)) for q in g.aims(pid, key)] + [0])
        return best if best >= 8 else 0
    if key == "copy_again":
        return 0.1
    if key == "seed":
        return 8 if me.life >= 16 else 2
    if key == "break_rusty":
        return max([5 + C.mv(x.card) for x in theirs()] + [0])
    if key == "works_stop":
        return 3 * len(g.aims(pid, key)) if len(g.aims(pid, key)) >= 2 else 0
    if key == "life_back":
        return -1
    if key == "free_open":
        return 6 if any(not v["used"] and g.cards[v["id"]]["cost"].get("keys", 1) >= 2 for v in me.vault) and not g.stockpile_shut(pid) else 0
    if key == "unless_gear":
        return 3
    return 0


def _overload(g, pid, n):
    opp, me, foe = 1 - pid, g.p[pid], g.p[1 - pid]
    if n >= me.life or (me.rads + n >= 8 and not (n >= foe.life)) or (_whole(g, pid) and me.rads + n >= 5):
        return -40
    if n >= foe.life:
        return 100
    theirs = sum(_prize(g, x) for x in g.survivors(opp) if _falls(g, x, n))
    ours = sum(_prize(g, x) for x in g.survivors(pid) if _falls(g, x, n))
    return (theirs - 1.2 * ours) / 3.0 - 0.6 * n


def _new_question(g, pid, kind, d, opts):
    """Answers to the questions the new lines ask. None: not one of them."""
    me, foe, opp = g.p[pid], g.p[1 - pid], 1 - pid
    if kind == "resource":
        return 0                                         # its own faction's comes first
    if kind == "x":
        return max(range(len(opts)), key=lambda i: _overload(g, pid, opts[i]["value"]))
    if kind == "howmany":
        return len(opts) - 1
    if kind == "seer":
        c = d["show"][0]
        return 0 if len(opts) > 1 and me.rads <= 3 and _keep_worth(g, pid, c) >= 5 else len(opts) - 1
    if kind == "whose":
        return next(i for i, o in enumerate(opts) if o["value"] == pid) if any(o["value"] == pid for o in opts) else 0
    if kind == "order":                                  # our own deck: the best first; theirs: the worst
        sign = 1 if opts[0]["whose"] == pid else -1
        return max(range(len(opts)), key=lambda i: sign * _keep_worth(g, opts[0]["whose"], opts[i]["card"]))
    if kind == "offer":
        return 0
    if kind == "swap":
        c0 = opts[0]["offered"]
        low = min(range(1, len(opts)), key=lambda i: _keep_worth(g, pid, opts[i]["card"]))
        return low if _keep_worth(g, pid, c0) > _keep_worth(g, pid, opts[low]["card"]) + 1 else 0
    if kind == "gift":                                   # one of ours for two new ones: yes, the one we would miss least
        return min(range(1, len(opts)), key=lambda i: _keep_worth(g, pid, opts[i]["card"])) if len(me.deck) > 6 else 0
    if kind == "cut":
        return 0
    if kind == "ransom":
        spare = [i for i, o in enumerate(opts) if o["tag"] == "give" and g.perm(o["value"]).slot not in ("relic1", "relic2")]
        c = opts[0]["against"]
        low = min(spare, key=lambda i: C.mv(g.perm(opts[i]["value"]).card), default=None)
        return low if low is not None and C.mv(g.perm(opts[low]["value"]).card) < (3 + 2 * c["cost"].get("keys", 0) if c["vault"] else C.mv(c)) else 0
    if kind == "weather":
        up = lambda q: sum(g.stats(x)[0] for x in g.survivors(q))
        want = "still"
        if foe.rads >= 9 and me.rads < 9 or (foe.rads > me.rads and me.rads <= 4):
            want = "acid"
        elif me.rads >= 5:
            want = "still"
        if want == "still" and len(g.survivors(opp)) > len(g.survivors(pid)) + 1:
            want = "ash"
        return next(i for i, o in enumerate(opts) if o["value"] == want)
    if kind == "debtrad":
        return 1 if me.rads <= 2 else 0
    if kind == "comeback":
        return 0
    return None

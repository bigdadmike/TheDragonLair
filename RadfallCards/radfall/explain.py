"""RADFALL: the Card Game - why, in plain words (GEM-584, Duet). Reads the table and never changes it.

why_not     why a card cannot be played now, or "" when it can
left_undone what you most likely forgot, before the turn ends
clock_notes what could end the game at the next turn or the one after
cost_notes  what is making a card cost more or less today
stat_notes  why a survivor's numbers are not the ones on its card
keyword_notes   a line for each keyword on a card
attack_notes, block_notes, debt_notes, blows   what a fight will do, before it is settled
"""
import re

from . import cards as C
from .engine import kwn

KEYWORDS = {
    "Outrider": "can attack, and be spent, on the turn it arrives.",
    "Aloft": "only Aloft or Spotter can block it.",
    "Spotter": "can block Aloft.",
    "Hardened": "the first {n} damage to it each turn does nothing.",
    "Rooted": "their cards can't move or spend it, and once a game it shrugs off dying.",
    "Haul": "when it attacks, you may move one Gear onto it from another survivor you control.",
    "Salvage": "when it dies, you get a Scrap token (one resource of any type).",
    "Glow": "you get {n} Rad{s} when it arrives.",
    "Irradiate": "when it hits a player in a fight, they get {n} Rad{s}.",
    "Echo": "the effect happens again at the start of your next turn.",
    "Shardcast": "break {n} Shard{s} and cast it for nothing, at any time you could cast a Tactic.",
    "Debt": "short of resources? Cast it for {n} less and owe {n}. You pay the Debt, or lose that much Life, at the start of your turn. Either way 1 comes off.",
}
WORDS = [   # words in a card's text, for the reader: (what to look for, the line)
    (r"\b(?:Crew|Muscle) (\d+)(?! less| more)", "Muscle {n}: spend survivors with {n} strike between them, and it fights as a survivor until the turn ends."),
    (r"\bEquip \{?(\d+)", "Equip {n}: pay {n} in your Main step to put it on a survivor."),
    (r"\bPurge (\d+)", "Purge {n}: take up to {n} Rad{s} off one player."),
    (r"\bJam (\d+)", "Jam {n}: {n} Rust. Each Rust makes the thing cost 1 more to use; 2 on a Gear or 3 on a Rig or Outpost Seizes it."),
    (r"\bDig (\d+)", "Dig {n}: look at your top {n} cards and bury any you don't want."),
    (r"\bScrounge (\d+)", "Scrounge {n}: look at your top {n} cards and take a Gear or a Site."),
    (r"\bToll (\d+)", "Toll {n}: they pay {n}, or it doesn't happen."),
    (r"\b[Ss]pend (?:up to \w+ )?target (?:\w+ )?survivor", "Spending an attacker takes it out of the fight."),      # 0.4.22 by hand: the log said so, the card did not
    (r"\bLast Stand\b", "Last Stand: works while you have 10 Life or less."),
    (r"\bLock .*? away\b|\bLock away\b", "Lock away: set aside, out of play. It comes back only if the card says so."),
]


def _fill(line, n):
    if str(n) == "1":                                        # "look at your top 1 cards and bury any" (0.4.21 by hand)
        line = line.replace("your top {n} cards and bury any you don't want", "your top card and bury it if you don't want it").replace("your top {n} cards and take a Gear or a Site", "your top card and take it if it is a Gear or a Site")
    return line.replace("{n}", str(n)).replace("{s}", "" if str(n) == "1" else "s")


def keyword_notes(card, extra=()):
    """One line for each keyword on the card, its own first, then the ones its text uses."""
    out, seen = [], set()
    for k in list(card.get("keywords", [])) + list(extra):
        word = k.split(" ")[0]
        if word in KEYWORDS and word not in seen:
            seen.add(word)
            n = k.split(" ")[-1]
            out.append(C.shown("%s: %s" % (k, _fill(KEYWORDS[word], n if n.isdigit() else 1))))
    text = card.get("text", "")
    for rx, line in WORDS:
        m = re.search(rx, text)
        if m and line.split(" ")[0] not in seen:
            seen.add(line.split(" ")[0])
            out.append(C.shown(_fill(line, m.group(1) if m.groups() else 1)))
    for k in KEYWORDS:                                   # "Survivors with Hardened", "gains Aloft"
        if k not in seen and k not in ("Debt", "Glow") and re.search(r"\b%s\b" % re.escape(C.shown(k)), text):
            m = re.search(r"\b%s (\d+)" % k, text)
            seen.add(k)
            out.append(C.shown("%s: %s" % (k + (" " + m.group(1) if m else ""), _fill(KEYWORDS[k], m.group(1) if m else 1))))
    return out


def cost_notes(g, pid, card, slot=None):
    """["Costs 1 more now: The Thousand-Pane Colossus."]"""
    if card.get("vault"):
        k = card["cost"].get("keys", 1) - g.key_cost(pid, card)
        return ["No Keys for it, this once."] if g.p[pid].free_open else ["Costs %d Key%s less now." % (k, "" if k == 1 else "s")] if k > 0 else []
    out = []
    if slot in ("gate", "well") and card.get("enters_tapped"):       # the card says "enters spent", and from there it doesn't (Dexter, 0.4.19 by hand)
        out.append("From your Ground it comes in ready.")
    for n, who in g.cost_parts(pid, card, slot):
        if n:
            out.append("Costs %d %s now: %s." % (abs(n), "more" if n > 0 else "less", who))
    glow = next((int(k.split(" ")[1]) for k in card.get("keywords", []) if k.startswith("Glow ")), 0)
    worn = g.rads_less(pid) if glow else []
    if worn:                                             # 0.4.19: Filter Mask and its like
        left = max(0, glow - sum(n for _, n in worn))
        out.append("You would get %s from it now: %s." % ("%d Rad%s" % (left, "" if left == 1 else "s") if left else "no Rads", ", ".join(y.name for y, _ in worn)))
    return out


def toll_notes(g, pid, card, slot=None):
    """Whoever sits ready across the table with a Toll, and what you would have left to pay it with. For a Tactic or a Plan of yours that can be
    cast now. Only what lies on the table: a card in their hand is never hinted at. (Dexter, by hand on 0.4.17: three Keys' worth lost to one Clerk.)"""
    if g.over or card["kind"] not in ("Tactic", "Plan") or any(e["do"] == "counter" for e in card["effects"]):
        return []
    was = getattr(g, "source", None)                     # abilities() notes whose card it is reading
    tolls = [(g.perm(a["value"][1]).name, g.perm(a["value"][1]).card["uses"][a["value"][2]]["toll"]) for a in g.abilities(1 - pid, "counter")
             if a["value"][0] == "ability"]
    g.source = was
    if not tolls:
        return []
    extra, free = (0, True) if card.get("vault") else g.cost_of(pid, card, slot)
    plan = [] if free else g.plan_payment(pid, card["cost"], extra, card=card)
    if plan is None:
        return []
    left = max(0, len(g.sources(pid)) - len(plan))
    out = []
    for name, n in sorted(set(tolls), key=lambda t: (-t[1], t[0])):
        out.append("%s is ready to ask a Toll of %d for it. %s" % (name, n, "You would have %d left, enough to pay." % left if left >= n else
                                                                      "You would have %s left: it could be cancelled." % (left or "nothing")))
    return out


def _cost_line(g, pid, card, extra):
    """What is missing to pay for it."""
    cost = card["cost"]
    src = g.sources(pid)
    pips = cost.get("pips", {})
    need = max(0, cost.get("generic", 0) + extra) + sum(pips.values())
    for f, n in pips.items():
        have = sum(1 for s in src if f in s[1] or s[2])
        if have < n:
            word = g.factions.get(f, {}).get("resource", f)
            return "It needs %s%s; your ready Sites make %s." % ("%d " % n if n > 1 else "", word, have or "none")
    if len(src) < need:
        return "It costs %d; you have %d ready to spend." % (need, len(src))
    return "Your ready Sites can't make the right mix for it."


def why_not(g, pid, card, where="hand", slot=None):
    """Why this card is not lit now. "" when it can be played, or when the game is over."""
    d = g.pending
    if g.over or d is None:
        return ""
    me = g.p[pid]
    kind = card["kind"]
    counter = any(e["do"] == "counter" for e in card["effects"])
    fast = kind == "Tactic" or kwn(card["keywords"], "Ambush")
    if d["pid"] != pid or d["kind"] not in ("main", "respond", "counter"):
        return ""
    if any(o.get("card") is card and o.get("tag") in ("cast", "site") for o in d["options"]):
        return ""
    if card.get("blank"):
        return "None of its lines run on this table yet."
    if counter:
        return "It answers a Tactic or a Plan as the other side casts it. An answer can't be answered."
    if d["kind"] == "counter":
        return "Only a card or a Toll that cancels can answer here."
    if d["kind"] != "main" and not fast:
        return "Play it in your own Main step."
    if kind == "Site":
        return "You have played your Site this turn." if me.site_played else ""
    if slot == "icon" and me.icon_cast:
        return "Your Icon can be cast once a game."
    if card["type"] in ("Legend", "Icon") and any(x.card["id"] == card["id"] for x in g.mine(pid)):
        return "There is only one %s, and it is in play." % card["name"].split(",")[0]
    bar = g.barred(pid, card)
    if bar:
        return "%s: with %d Rads or more you can't cast what costs %d or more." % (bar[0], bar[1], bar[2])
    if card["vault"]:
        shut = g.stockpile_shut(pid)
        if shut:
            return "The Stockpile is %s." % shut
        kc = g.key_cost(pid, card)
        if me.keys < kc:
            return "It takes %d Keys; you have %d." % (kc, me.keys)
    if kind in ("Tactic", "Plan") and not g.has_aim(pid, card):
        return "There is nothing to aim it at."
    if slot in ("relic1", "relic2") and not g.relic_bearers(pid):
        off = g.officers(pid)
        return "Everyone who could carry it has a Relic already." if off else "A Relic needs your Chief, Lieutenant or Warden in play to carry it."
    if not card["vault"]:
        extra, free = g.cost_of(pid, card, slot)
        if not free and g.plan_payment(pid, card["cost"], extra, card=card) is None:
            return _cost_line(g, pid, card, extra)
    return ""


def why_still(g, pid, x):
    """What a click on a card in play is told when it has nothing to do now. "" when the game waits for somebody else."""
    d = g.pending
    if g.over or d is None or d["pid"] != pid:
        return ""
    name = x.name.split(",")[0]
    if g.p[pid] is not g.p[x.ctrl]:
        return "%s is your rival's." % name
    if g.seized(x):
        return "%s is Seized: it does nothing until the Rust is off." % name
    if x.kind == "Gear":
        if any(o.get("gear") == x.uid for o in d["options"]):
            return ""                                    # it has something to do: Equip is on the list
        cost = int(x.card.get("equip", 1)) + x.rust
        h = g.perm(x.att) if x.att is not None else None
        if h is not None:
            who = h.name.split(",")[0]
            if d["kind"] != "main":
                return "%s works by itself while %s carries it. You can move it in your own Main step." % (name, who)
            if not any(s.uid != h.uid for s in g.survivors(pid)):
                return "%s works by itself while %s carries it. There is nobody else to carry it." % (name, who)
            return "%s works by itself while %s carries it. Moving it costs %d, and you can't pay that now." % (name, who, cost)
        if d["kind"] != "main":
            return "Give %s to a survivor in your own Main step." % name
        if not g.survivors(pid):
            return "%s needs a survivor to carry it, and you have none." % name
        return "Giving %s to a survivor costs %d, and you can't pay that now." % (name, cost)
    if x.tapped:
        return "%s is spent until your next turn." % name
    if g.weary(x):
        return "%s came in this turn and is Road-weary." % name
    if x.kind == "Rig" and not x.crewed and d["kind"] == "main" and g.fights_done and any(o["uid"] == x.uid for o in g.crews(pid)):
        return "This turn's fight is over. Putting %s to work now would only spend whoever works it." % name
    return "%s has nothing to do right now." % name


def pair_words(a, b):
    return C.shown("%+d/%+d" % (a, b))


def stat_notes(g, x):
    """["+1 strike and +1 guard: Malcolm Clan Banner"]"""
    out = [C.PUSH_WORDS["card"].format(n=a, your="your" if g.p[x.ctrl].human else "its") if who == "The Last Push" else "%s: %s" % (pair_words(a, b), who)
           for who, a, b in g.stat_parts(x)]
    for q in g.board:
        if q.att == x.uid and not g.seized(q) and q.card.get("grants"):
            out.append("%s: %s" % (", ".join(k for k in q.card["grants"]), q.name))
    return [C.shown(l) for l in out]


def relic_words(g, pid, o):
    """For the line that casts a Relic: who it goes to. 0.4.29, by hand: the Signet went straight onto Pell, and I had meant it for my Chief."""
    v = o.get("value")
    if o.get("tag") != "cast" or not isinstance(v, tuple) or not (set(v) & {"relic1", "relic2"}):
        return ""
    host, off = g.relic_goes_to(pid, "relic1" if "relic1" in v else "relic2")
    return ", straight onto %s" % host.name.split(",")[0] if host else ", and you say who carries it" if off else ""


def ends_you(g, pid, o):
    """Why casting this now would lose you the game by its own Rads; "" when it wouldn't. o: the option."""
    if o.get("tag") != "cast" or not o.get("card"):
        return ""
    own, sites, have = C.self_rads(o["card"])[0], rads_of_paying(g, pid, o), g.p[pid].rads
    if not own and not sites or g.lines_of(pid, "cellar") or g.rads_stopped(pid, None, ""):      # cellar: Rads don't end the game for this player (NetRunner, 0.4.25)
        return ""
    off = sum(k for _, k in g.rads_less(pid))
    lots = [max(0, k - off) for k in ([1] * sites + ([own] if own else []))[g.p[pid].rad_ward:]]      # each lot by itself: a ward stops one, and Gear takes some off each
    if have + sum(lots) < 10:
        return ""
    n = lots.pop() if own and lots else 0
    who, much = o["card"]["name"].split(",")[0], lambda k: "%d Rad%s" % (k, "" if k == 1 else "s")
    if sum(lots):
        return "Paying for %s gives you %s%s, and you have %d. At 10 you lose the game." % (who, much(sum(lots)), " and the card %s" % much(n) if n else "", have)
    return "%s gives you %s and you have %d. At 10 you lose the game." % (who, much(n), have)


def rads_of_paying(g, pid, o):
    """How many Rads the Sites that will pay for this card give (NetRunner, 0.4.25: at 8 Rads, Flash of Green paid for with The Ashfield ended the game and nothing said so)."""
    v, c = o.get("value"), o["card"]
    if "keys" in o or c.get("vault") or o.get("slot") in ("relic1", "relic2"):
        return 0
    plan = g.plan_payment(pid, c["cost"], sum(k for k, _ in g.cost_parts(pid, c, o.get("slot"))), less=v[3] if isinstance(v, tuple) and len(v) > 3 else 0, card=c)
    return sum(1 for x, f in plan or [] if f and x.card.get("rad_on") == f)


def in_the_deck(c, cost):
    """What a card in a list of your own deck is, after its name: "4 + Water, 5/5". cost: its cost in words. (0.4.29 by hand: Doomsday Archive listed eighteen names and nothing else.)"""
    bits = [cost] if cost else []
    if c.get("power") is not None and c.get("toughness") is not None and c["kind"] != "Gear":
        bits.append("%s/%s" % (c["power"], c["toughness"]))
    return ": " + ", ".join(bits) if bits else ""


def left_undone(g, pid):
    """What a player who ends the turn now most likely forgot; "" when nothing. Said once a turn, before the turn ends.
    0.4.24, by hand: a Site drawn late and never played, and a whole turn ended with nothing cast."""
    d = g.pending
    if g.over or d is None or d["pid"] != pid or d["kind"] != "main":
        return ""
    if any(o.get("tag") == "site" for o in d["options"]):
        return "You can still play a Site this turn."
    gift = next((o["card"]["name"] for o in d["options"] if o.get("tag") == "cast" and o.get("slot") in ("relic1", "relic2") and ", free)" in o["label"]), None)
    if gift:                                             # 0.4.29 by hand: Wenna's Pruning Hook lay there for a turn, and it costs nothing
        return "%s is free, and you haven't given it to anybody yet." % gift
    ready = sum(1 for x in g.mine(pid) if x.kind == "Site" and not x.tapped)
    can = [o["card"]["name"] for o in d["options"] if o.get("tag") == "cast" and o["card"]["kind"] not in ("Tactic", "Plan") and "keys" not in o and not ends_you(g, pid, o)]
    if not g.p[pid].spells_cast and can and ready >= 2:
        return "You've cast nothing this turn, and %d Sites are ready. You could cast %s." % (ready, can[0].split(",")[0])
    return ""


def citadel_missing(g, pid):
    """What The Citadel Stands still wants from this side, in words; [] when it is whole. Checks the same things as Game.stands."""
    r, pl, mine = C.RULES["citadel_stands"], g.p[pid], g.mine(pid)
    held = lambda slot: any(x.slot == slot and x.owner == pid for x in mine)
    lost = lambda slot: slot in pl.cit and pl.cit[slot]["state"] != "zone" and not held(slot)
    out = []
    for slot, need, word in (("chief", r["chief_in_play"], "your Chief"), ("lieutenant", r["lieutenant_in_play"], "your Lieutenant"), ("warden", r["warden_in_play"], "your Warden"), ("icon", r["icon_in_play"], "your Icon")):
        if need and not held(slot):
            fallen = slot in ("lieutenant", "warden") and lost(slot) and pl.cit[slot]["id"] in pl.discard      # 0.4.31 by hand: Moss was dead, and the line went on asking for a Warden
            out.append(word + (", lost for good" if fallen or slot == "icon" and pl.icon_cast else ""))
    if r["both_own_relics"]:
        n = sum(1 for s in ("relic1", "relic2") if not held(s))
        if n:
            out.append(("both Relics" if n == 2 else "a Relic") + (", lost for good" if any(lost(s) for s in ("relic1", "relic2")) else ""))
    if r["gate_and_well"]:
        out += [w for s, w in (("gate", "the Gate"), ("well", "the Well")) if not held(s)]
    hits, have = int(r.get("chief_reckoning_at_least", 0) or 0), g.p[1 - pid].reck
    if have < hits:
        out.append("%d%s damage to the other player from your Chief" % (hits - have, "" if not have else " more"))      # 0.4.29 by hand: "from your Chief's own hits" read as if a blocked one counted
    if pl.life < r["life_at_least"]:
        out.append("%d Life (you have %d)" % (r["life_at_least"], pl.life))
    if pl.rads >= r["rads_below"]:
        out.append("fewer than %d Rads (you have %d)" % (r["rads_below"], pl.rads))
    return out


def clock_notes(g, me):
    """The ways this game could end at the next turn or the one after, in words for the player: [(line, True when it is against you)].
    0.4.24, by hand: The Lens' Citadel stood for two turns and took the game, and only two words in the rival's bar said so."""
    out = []
    if g.over:
        return out
    r = C.RULES["citadel_stands"]
    held = r["held_since_your_last_upkeep"]
    for q in (1 - me, me):
        pl = g.p[q]
        if not g.stands(q):
            continue
        soon = pl.standing or not held                       # it has stood through one start of a turn: the next one ends the game
        if q == me:
            out.append(("Your Citadel is %s. Keep it whole, stay at %d Life or more and under %d Rads, and you win at the start of your %s." % (
                "Standing" if soon else "complete", r["life_at_least"], r["rads_below"], "next turn" if soon else "turn after next"), False))
            continue
        short = lambda x: x.name.split(",")[0]
        at = {x.slot: x for x in g.mine(q) if x.slot and x.owner == q}
        pieces = [short(at[k]) for k, need in (("chief", r["chief_in_play"]), ("lieutenant", r["lieutenant_in_play"]), ("warden", r["warden_in_play"]), ("icon", r["icon_in_play"])) if need and k in at]
        if r["both_own_relics"]:
            pieces.append("a Relic")
        if r["gate_and_well"]:
            pieces.append("the Gate or the Well")
        out.append(("Your rival's Citadel is %s. That wins the game at the start of the rival's %s." % ("Standing" if soon else "complete", "next turn" if soon else "turn after next"), True))
        out.append(("To stop it, get one of these off the table: %s. %sOr bring the rival under %d Life, or to %d Rads." % (", ".join(pieces), "You can attack %s in a Fight. " % short(at["icon"]) if "icon" in at and at["icon"] in g.icons(q) else "", r["life_at_least"], r["rads_below"]), True))
    for q in (me, 1 - me):                                   # q: who the Reckoning is against
        c = g.chief(1 - q)
        if c is not None and g.is_surv(c):
            hit = g.stats(c)[0]
            if g.p[q].reck < 15 <= g.p[q].reck + hit and g.p[q].reck:
                who = c.name.split(",")[0]
                out.append(("One more hit from %s ends the game: the Reckoning against %s is at %d of 15." % (who, "you" if q == me else g.p[q].name, g.p[q].reck), q == me))
    return [(C.shown(l), bad) for l, bad in out]


def side_notes(g, viewer, q):
    """What a card has left standing over one side of the table: [(line, a card to read or None)]."""
    pl, out = g.p[q], []
    n = g.push_on(g.turn_no)
    if n:
        out.append((C.PUSH_WORDS["numbers"].format(n=n, your="your" if q == viewer else "their"), None))
    elif q == viewer and g.push_on(g.turn_no + 2):
        out.append(("Next round: The Last Push", None))
    if pl.pool:
        out.append(("Waiting to be spent: %s" % g.pool_words(q), None))
    c = g.top_card(viewer, q)
    if c is not None:
        out.append(("Top of the deck: %s" % c["name"], c))
    for o, cid in pl.auction:
        if g.p[o].deck and g.p[o].deck[0] == cid:
            out.append(("Turned over: %s" % g.cards[cid]["name"], g.cards[cid]))
    for s in pl.seeds:
        out.append(("%s: %d of %d Seed" % (s["card"]["name"], s["n"], s["need"]), s["card"]))
    for c0, _ in pl.later:
        out.append(("Next turn: a second %s" % c0["name"], c0))
    if pl.rad_ward:
        out.append(("The next Rads are stopped", None))
    if pl.free_open:
        out.append(("One Stockpile card is free of Keys", None))
    for n, who in pl.tolls:
        out.append(("Cards cost %d more to cast: %s" % (n, who.split(",")[0]), None))
    if q == viewer and g.weather_now() and g.weather != "still":
        out.append(({"dust": "Dust: Aloft can't attack", "ash": "Ash-Fall: -1 strike for everybody", "acid": "Acid Rain"}[g.weather], None))
    return [(C.shown(l), c) for l, c in out]


def perm_notes(g, x):
    """What a card in play is doing that its own words don't say."""
    out = []
    if x.holds:
        out.append("Holds %s. Back in play when this leaves." % ", ".join(g.cards[cid]["name"].split(",")[0] for _, cid, _ in x.holds))
    if x.stopped is not None and x.rust:
        out.append("Seized until %s's next turn." % g.p[x.stopped].name)
    if x.miles:
        out.append("%d of 5 Mile counters." % x.miles)
    if getattr(x, "unblockable", -1) == g.turn_no:
        out.append("Can't be blocked this turn.")
    if getattr(x, "hide", -1) == g.turn_no:
        out.append("Can't be targeted this turn.")
    if x.eot:
        out.append("%s until the turn ends." % ", ".join(sorted(set(x.eot))))
    if x.owner != x.ctrl and x.lender is None:
        out.append("%s's card." % g.p[x.owner].name)
    return [C.shown(l) for l in out]


# ---------- fights ----------
def _left(g, x):
    return g.stats(x)[1] - x.damage + max(0, kwn(g.keywords(x), "Hardened") - x.hard_used)


def _saved(g, x):
    return g.has(x, "Rooted") and not x.rooted_used


def clash(g, a, bs):
    """(does the attacker fall, [does each blocker fall]) if they trade blows as things stand. The engine's own order: who strikes first, then the rest."""
    p, left_a = g.blow(a), _left(g, a)
    lefts = [_left(g, b) for b in bs]
    quick, a_quick = [g.strikes_first(b) for b in bs], g.strikes_first(a)

    def a_hits():
        pool = p
        for k in range(len(bs)):
            give = pool if k == len(bs) - 1 else min(pool, max(0, lefts[k]))
            lefts[k] -= give
            pool -= give
    if a_quick or any(quick):
        if a_quick:
            a_hits()
        left_a -= sum(g.blow(b) for b, q in zip(bs, quick) if q)
        slow = [b for b, q, l in zip(bs, quick, lefts) if not q and l > 0]
        if not a_quick and left_a > 0:
            a_hits()
            slow = [b for b, q in zip(bs, quick) if not q]
        left_a -= sum(g.blow(b) for b in slow) if (a_quick or left_a > 0) else 0
    else:
        a_hits()
        left_a -= sum(g.blow(b) for b in bs)
    return left_a <= 0, [l <= 0 for l in lefts]


def _fate(g, a, bs):
    down, downs = clash(g, a, bs)
    short = lambda x: x.name.split(",")[0]
    say = []
    for x, d in [(a, down)] + list(zip(bs, downs)):
        if d:
            say.append("%s %s" % (short(x), "holds on (Rooted)" if _saved(g, x) else "falls"))
    if not say:
        return "nobody falls"
    if len(say) == 1 + len(bs) and all(s.endswith(" falls") for s in say):
        return "both fall" if len(bs) == 1 else "all fall"
    return ", ".join(say)


def block_words(g, a, b):
    """For the line "Block with X": what comes of it."""
    first = [x for x in g.board if x.blocking == a.uid]
    say = _fate(g, a, first + [b])
    if b.slot == "chief" and not g.stockpile_shut(b.ctrl) and not g.has_text(b.ctrl, "open_anyway") and any(not v["used"] for v in g.p[b.ctrl].vault):
        if clash(g, a, first + [b])[1][-1] and not _saved(g, b):       # 0.4.24, by hand: ten Keys, and nothing to spend them on
            say += ", and your Stockpile shuts"
    if a.at == b.uid and g.blow(a):
        say += ". %s takes %d all the same" % (b.name.split(",")[0], g.blow(a))
    return say


def x_words(g, pid, n):
    """For the line "X is n" of Overload: who falls, and where it leaves both players. 0.4.25: it said the number and nothing else."""
    me, foe = g.p[pid], g.p[1 - pid]
    plan = g.plan_payment(pid, {"generic": n, "pips": {}}) or [] if n else []
    life = me.life - n - sum(x.card.get("life_cost") or 0 for x, _ in plan)
    less, ward, rads = sum(k for _, k in g.rads_less(pid)), me.rad_ward, me.rads
    for k in [1 for x, f in plan if f and x.card.get("rad_on") == f] + [n]:       # a Site that charges Rads for this, and then X itself
        k = 0 if g.rads_stopped(pid, None, "") else max(0, k - less)
        if k and ward:
            k, ward = 0, ward - 1
        rads += k
    down = [x for x in g.board if g.is_surv(x) and n and _left(g, x) <= n and not _saved(g, x)]
    ours, theirs = sum(1 for x in down if x.ctrl == pid), sum(1 for x in down if x.ctrl != pid)
    falls = lambda k: "%d of %%s falls" % k if k == 1 else "%d of %%s fall" % k
    say = [falls(k) % whose for k, whose in ((theirs, "theirs"), (ours, "yours")) if k] or ["nobody falls"]
    glow = rads >= 10 and not g.lines_of(pid, "cellar")
    say = " and ".join(say)
    lost = "at 0 Life" if life <= 0 else "at 10 Rads" if glow else ""
    if foe.life - n <= 0:
        return "%s. %s" % (say, "Both sides fall, and it's a draw" if lost else "It wins you the game")
    if lost:
        return "%s. You lose, %s" % (say, lost)
    return "%s. You: %d Life, %d Rad%s. They: %d Life" % (say, life, rads, "" if rads == 1 else "s", foe.life - n)


def _can_block(g, b, a):
    return g.can_block(b, a)


def _held(g, send, ready, hit):
    """The most strike the blockers could stop between them, one attacker each, strongest first. (0.4.16 by hand: a Clerk who cannot
    reach an Aloft Skiff was counted as ready to block it.)"""
    took = {}                                            # blocker: the attacker it is set against

    def place(x, seen):
        for b in ready:
            if b.uid not in seen and _can_block(g, b, x):
                seen.add(b.uid)
                if b.uid not in took or place(took[b.uid], seen):
                    took[b.uid] = x
                    return True
        return False
    return sum(hit[x.uid] for x in sorted(send, key=lambda x: -hit[x.uid]) if place(x, set()))


def shooters(g, pid):
    """[(name, damage)]: what pid has ready that can hit one attacker before blocks are set (Sola's Burning Lens, a turret on the wall)."""
    out = []
    for x in g.mine(pid):
        if x.tapped or g.weary(x) or (x.kind == "Gear" and x.att is None) or (x.kind == "Rig" and not x.crewed) or g.seized(x):
            continue
        for u in x.card.get("uses", []):
            e = u["effect"]
            if e["do"] == "damage" and len(e["args"]) > 1 and e["args"][1] in ("attacker", "surv", "any") and not u["main_only"] and not u.get("toll") and not u.get("sac") and not u.get("price") \
                    and u["cost"] + x.rust <= len(g.sources(pid)):
                out.append((x.name, int(e["args"][0])))
                break
    return out


def free_relic(g, pid):
    """The first Relic still in this side's Citadel that an officer on the table could carry, or ""."""
    if not g.relic_bearers(pid):
        return ""
    return next((g.cards[c["id"]]["name"] for c in (g.p[pid].cit.get(s) for s in ("relic1", "relic2")) if c and c["state"] == "zone"), "")


def may_answer(g, pid):
    """Could this side answer a fight with a card, as far as anybody at the table can see? Cards in hand and something to pay with, or Keys and an open Stockpile."""
    p = g.p[pid]
    return bool(p.hand and (g.sources(pid) or p.shards)) or bool(any(not v.get("used") for v in p.vault) and (p.keys or p.free_open) and not g.stockpile_shut(pid))


def attack_notes(g, pid, uids):
    """What the attackers picked so far could do, and what they leave behind. Lines for the list, shortest first."""
    foe, me = g.p[1 - pid], g.p[pid]
    send = [g.perm(u) for u in uids if g.perm(u) is not None]
    ready = [b for b in g.survivors(1 - pid) if not b.tapped]
    out = []
    if send:
        gift = free_relic(g, pid)
        if gift:                                         # 0.4.32 by hand: Garrick went in 4/3 and died, with his Cask Hook in the Citadel for nothing
            out.append("%s is free, and nobody carries it yet." % gift)
        hit = g.charge(send)                             # what they add to one another as they go counts (0.4.17)
        total = sum(hit.values())
        open_ = [x for x in send if not any(_can_block(g, b, x) for b in ready)]
        able = [b for b in ready if any(_can_block(g, b, x) for x in send)]
        sure = total - _held(g, send, able, hit)              # the least that gets past if everyone who can block does
        if total >= foe.life and sure < foe.life:
            out.append("%d if nobody blocks: that would finish %s (%d Life)." % (total, foe.name, foe.life))
        elif sure >= foe.life:
            out.append("At least %d gets through%s: that finishes %s." % (sure, ", unless they answer with a card" if may_answer(g, 1 - pid) else "", foe.name))      # 0.4.32 by hand: 10 was sure, a Flare took one of them and 8 got through
        else:
            out.append("%d if nobody blocks, leaving %s at %d Life." % (total, foe.name, foe.life - total))
        who = "ready to block" if len(able) == len(ready) else "ready who can block %s" % ("it" if len(send) == 1 else "these")
        many = "nobody" if not able else len(able) if len(able) == len(ready) else "%d of %d" % (len(able), len(ready))
        out.append("%s has %s %s%s." % (foe.name, many, who, (", so at least %d gets through" % sure) if 0 < sure < foe.life and ready else ""))
        head = next((x for x in send if x.slot == "chief" and x.owner == pid), None)
        if head is not None:                             # 0.4.15 by hand: a fight that won by the Reckoning read as 4 Life short
            reck, short = foe.reck + hit[head.uid], head.name.split(",")[0]
            if reck >= 15:
                out.insert(0, "%s, %s wins it by the Reckoning (%d of 15 so far)." % ("Nobody can block" if head in open_ else "If nobody blocks", short, foe.reck))
            else:
                out.append("Unblocked, %s takes the Reckoning to %d of 15." % (short, reck))
        irr = sum(kwn(g.keywords(x), "Irradiate") for x in send)
        if irr:
            out.append("Up to %d Rad%s (they have %d of 10)%s." % (irr, "" if irr == 1 else "s", foe.rads, ", and ten ends it" if foe.rads + irr >= 10 else ""))
        frail = [x.name.split(",")[0] for x in send if not (g.has(x, "Rooted") and not x.rooted_used) and any(_can_block(g, b, x) and clash(g, x, [b])[0] for b in ready)]
        if frail:                                        # 0.4.15 by hand: a Chief sent into one bigger blocker, with no warning
            out.append("Blocked by the wrong one, %s falls." % frail[0] if len(frail) == 1 else "Blocked by the wrong one, these fall: %s." % ", ".join(frail))
        guns = shooters(g, 1 - pid)
        if guns:                                         # 0.4.25 by hand: an 8/8 Chief hit for 2 and 2, then blocked by a 5/4, and gone with the Stockpile
            n = sum(k for _, k in guns)
            line = "Before blocks they can hit an attacker for %d: %s." % (n, " and ".join(w.split(",")[0] for w, _ in guns) if len(guns) < 3 else "%d things of theirs are ready" % len(guns))
            soft = []
            for x in send:
                if x.name.split(",")[0] in frail:
                    continue
                was = x.damage, x.hard_used
                g.hurt(x, n)
                if x.damage >= g.stats(x)[1] or any(_can_block(g, b, x) and clash(g, x, [b])[0] for b in ready):
                    soft.append(x.name.split(",")[0])
                x.damage, x.hard_used = was
            if soft:
                line += " %s could fall to that%s." % (soft[0] if len(soft) == 1 else "Any one of %d" % len(soft), " and a block" if ready else "")
            out.append(line)
        for t in g.icons(1 - pid):
            out.append("You can send some of them at %s instead: that's the next question." % t.name.split(",")[0])
        tax = g.gate_tax(pid) * len(send)
        if tax:
            have = len(g.sources(pid))
            out.append("The gate tax for these is %d%s." % (tax, "" if have >= tax else ", and you have %d ready to spend: somebody stays home" % have))
    # 0.4.17: all of them at once, with whatever they add to one another (Garrick's +1 for everybody). Whoever is held down stays down.
    back = sum(g.charge([x for x in g.survivors(1 - pid) if not x.lock and x.kind != "Rig"], later=True).values())
    stay = [x for x in g.survivors(pid) if not x.tapped and x.uid not in set(uids)]
    if back:
        out.append("Next turn they could swing %d at you (%d Life). You keep %s home." % (back, me.life, len(stay) or "nobody"))
    return [C.shown(l) for l in out]


def icon_notes(g, pid, uids):
    """Under "who goes for the Icon?": what it takes, what these do to it, and what is left for the player."""
    t = g.perm(g.pending["options"][0]["icon"])
    foe, short = g.p[1 - pid], t.name.split(",")[0]
    need, ways = _left(g, t), [g.perm(o["value"]) for o in g.pending["options"]]
    hit = g.charge(ways)
    send, rest = [x for x in ways if x.uid in set(uids)], sum(hit[x.uid] for x in ways if x.uid not in set(uids))
    out = []
    if send:
        ready = [b for b in g.survivors(1 - pid) if not b.tapped and b is not t]       # one it blocks itself hits it all the same
        total = sum(hit[x.uid] for x in send)
        sure = total - _held(g, send, [b for b in ready if any(_can_block(g, b, x) for x in send)], hit)
        falls = "shrugs it off, once (Rooted)" if _saved(g, t) else "falls"
        out.append("%d of the %d it takes: it stands." % (total, need) if total < need
                   else "However they block, %s %s." % (short, falls) if sure >= need else "%s %s if nobody blocks these (%d, and it takes %d)." % (short, falls, total, need))
        back = g.blow(t)
        if back:
            out.append("It strikes back at one of them for %d. %s chooses which." % (back, foe.name))
        out.append("The rest: %d at %s (%d Life)." % (rest, foe.name, foe.life) if rest else "Nobody is left to go for %s." % foe.name)
    else:
        out.append("It takes %d damage in this one turn to bring %s down. What it takes wears off when the turn ends." % (need, short))
        out.append("With nobody at it: %d at %s (%d Life)." % (rest, foe.name, foe.life))
    return [C.shown(l) for l in out]


def _at_icons(g, ups):
    """[(the Icon, what it takes in this fight)] for these attackers, nobody in the way of them. Whoever the Icon blocks itself hits it too
    (0.4.29, by hand: "takes 9 and stands", and Josiah, whom it blocked, made it 12)."""
    out = []
    for t in [x for x in g.board if any(a.at == x.uid for a in ups)]:
        out.append((t, sum(g.blow(a) for a in ups if a.at == t.uid) + sum(g.blow(a) for a in g.board if a.attacking and t.blocking == a.uid)))
    return out


def icon_fate(g, t, n):
    need = _left(g, t)
    return "%s takes %d of the %d that bring it down: it stands." % (t.name.split(",")[0], n, need) if n < need else "%s takes %d and %s (%d are enough)." % (
        t.name.split(",")[0], n, "holds on, once (Rooted)" if _saved(g, t) else "falls", need)


def block_notes(g, pid):
    """While you choose blocks: how much is still coming."""
    me = g.p[pid]
    ups = [a for a in g.board if a.attacking and a.ctrl != pid]
    if not ups:
        return []
    met = {b.blocking for b in g.board if b.blocking is not None}
    at_it = _at_icons(g, [a for a in ups if a.uid not in met])
    ups = [a for a in ups if a.at is None]
    coming = sum(g.blow(a) for a in ups if a.uid not in met)
    if coming:
        left = me.life - coming
        out = ["%d coming in: with no %s %s." % (coming, "more blocks" if met else "blocks", "you would be at %d Life" % left if left > 0 else "it is over, you have %d Life" % me.life)]
    else:
        out = ["Nothing more is coming at you." if at_it else "Nothing more is coming in."]
    for t, n in at_it:
        out.append(("With no more blocks, " if met else "With no blocks, ") + icon_fate(g, t, n))
    if g.push(1 - pid):
        out.append(C.PUSH_WORDS["blocking"])
    irr = sum(kwn(g.keywords(a), "Irradiate") for a in ups if a.uid not in met)
    if irr:
        out.append("And %d Rad%s (you have %d of 10)." % (irr, "" if irr == 1 else "s", me.rads))
    chief = next((a for a in ups if a.slot == "chief" and a.owner != pid and a.uid not in met), None)
    if chief is not None:
        out.append("%s, their Chief, has dealt you %d of 15%s." % (chief.name.split(",")[0], me.reck, ": unblocked, that ends it" if me.reck + g.blow(chief) >= 15 else ""))
    return out


def debt_notes(g, pid):
    """Under the Debt question: one counter comes off whichever way it is answered."""
    left = g.p[pid].debt - 1
    return ["Either way 1 Debt comes off%s." % (", and you still owe %d" % left if left else ", and you owe nothing")]


def blows(g):
    """Once blocks are set: a line for each attacker."""
    out = []
    short = lambda x: x.name.split(",")[0]
    through = 0
    at_it = _at_icons(g, [x for x in g.board if x.attacking and not any(b.blocking == x.uid for b in g.board)])
    who = None
    for a in [x for x in g.board if x.attacking]:
        bs = [b for b in g.board if b.blocking == a.uid]
        who = 1 - a.ctrl
        if bs:
            out.append("%s v %s: %s." % (short(a), " and ".join(short(b) for b in bs), _fate(g, a, bs)))
        elif a.at is not None:
            pass                                         # told with its Icon, below
        else:
            through += g.blow(a)
            if a.slot == "chief" and a.owner == a.ctrl:
                n = g.p[who].reck + g.blow(a)
                out.append("%s takes the Reckoning to %d of 15%s." % (short(a), n, ": that ends it" if n >= 15 else ""))
    if who is not None:
        left = g.p[who].life - through
        for t, n in at_it:
            out.insert(0, icon_fate(g, t, n) + (" It strikes back at one for %d." % g.blow(t) if g.blow(t) else ""))
        out.insert(0, ("Nobody gets through to %s." % g.p[who].name if at_it else "Everyone is blocked.") if not through else "%d gets through: %s would be at %d Life." % (through, g.p[who].name, left) if left > 0
                   else "%d gets through, and %s has %d Life." % (through, g.p[who].name, g.p[who].life))
    return out

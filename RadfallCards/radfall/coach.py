"""Tips for a first game (0.4.26, Duet): one short line the first time each thing comes up, with the names and numbers that are on the table.

tip(g, pid, seen) -> (key, words) or None. It reads the game and changes nothing. The caller keeps `seen`.
The words are stand-ins of mine until Shakespeare has read them."""
from . import cards as C, explain as X

VOICE = "Wenna says"
FIRST = {"you": "hollow", "rival": "road", "diff": "story", "dice": "game"}
SEEDS = (113, 87, 9, 2)                                     # deals a careful player and a careless one both win, with most of the game coming up on the way (tools/first_game.py)


def _n(n, one, many=None):
    return "%d %s" % (n, one if n == 1 else many or one + "s")


def _name(x):
    return x["name"].split(",")[0]


def stopped(g, pid):
    """The card of ours the other side has just cancelled, or None."""
    last = [l for l in g.log[-3:] if l]
    if last and last[-1].endswith(" is cancelled.") and g.turn == pid:
        return last[-1][:-len(" is cancelled.")].split(",")[0]
    return None


def _main(g, pid, d):
    me, foe, opts = g.p[pid], g.p[1 - pid], d["options"]
    tags = {o.get("tag") for o in opts}
    cast = [o for o in opts if o.get("tag") == "cast"]
    plain = [o for o in cast if not o.get("slot") and "keys" not in o]
    slot = lambda *s: next((o for o in cast if o.get("slot") in s), None)
    mine = g.survivors(pid)
    ready = sum(1 for x in g.mine(pid) if x.kind == "Site" and not x.tapped)
    gone = stopped(g, pid)
    if gone:
        yield "stopped", "They stopped %s. It's gone, and so is what you paid for it. While they have Keys or ready Sites that can happen, so lead with something you can spare." % gone
    if "site" in tags:
        yield "site", "Play a Site first. You get one a turn, and Sites pay for everything else. Two more wait in your Citadel, the Gate and the Well, so you won't run dry early."
    o = slot("chief")
    if o:
        yield "chief", "You can call your Chief, %s. Only a Chief opens your Stockpile, and only a Chief's hits count for the Reckoning. If yours falls, it comes back to the Citadel and costs 2 more." % _name(o["card"])
    o = slot("relic1", "relic2")
    if o:
        yield "relic", "%s is a Relic: free, once, for your Chief, Lieutenant or Warden. If it ever leaves the table it's lost for good, so don't hold it back, but do keep its bearer alive." % _name(o["card"])
    o = next((o for o in plain if o["card"]["kind"] == "Survivor"), None)
    if o:
        yield "survivor", "%s can come out now. The left number is what a survivor hits with, the right one is what it takes to drop it. Your Sites pay by themselves." % _name(o["card"])
    if any(x.sick and not g.has(x, "Outrider") for x in mine):
        yield "weary", "Whoever has just come in is Road-weary: no attacking until your next turn. They can still block."
    if "fight" in tags:
        yield "fight", "Somebody can attack. Press Fight, choose who goes, and read the lines under the list before you send them. Backing out costs nothing."
    if any("keys" in o for o in cast):
        yield "stockpile", "Your Stockpile is open. Those cards cost Keys, not Sites, and you have %s for the whole game. Each one works once." % _n(me.keys, "Key")
    if "equip" in tags:
        yield "gear", "Gear needs somebody to carry it. When its bearer falls, the Gear stays, and you can hand it to the next one."
    if "crew" in tags:
        yield "rig", "A Rig fights when somebody works it. Whoever works it is spent, so it's worth it when the Rig hits harder than they do."
    if slot("icon"):
        yield "icon", "%s is your Icon, the biggest thing you own. You can call it once a game." % _name(slot("icon")["card"])
    if me.rads >= 3:
        yield "rads", "You have %s. They never wear off by themselves, and at 10 you lose. Cards that say Purge take them away." % _n(me.rads, "Rad")
    if foe.reck >= 7:
        yield "reckoning", "Your Chief has hit them for %d. At 15 that wins the game, whatever Life they have left. That's the Reckoning." % foe.reck
    elif me.reck >= 7:
        yield "their_reckoning", "Their Chief has hit you for %d. At 15 you lose, however much Life you have. Put somebody in its way." % me.reck
    want = X.citadel_missing(g, pid)
    if want and len(want) <= 4 and not any("lost" in w for w in want):
        yield "citadel", "There's a slow way to win too: your whole Citadel on the table for a full round. It's called The Citadel Stands, and all you still need is %s." % (", ".join(want[:-1]) + " and " + want[-1] if len(want) > 1 else want[0])
    if g.round_no() >= 13:
        yield "push", "From round 15 everybody hits harder, on both sides. Long games end."
    if g.fights_done:
        yield "after", "The fight is over. You can still cast with the Sites you have left. Then end the turn."
    if tags <= {"end"}:
        yield "nothing", "That's all you can do this turn, so end it. Next turn your Sites are ready again, and you may play one more."
    if ready >= 1 and plain:
        yield "spend", "Sites you don't use are wasted when the turn ends. Look for something you can still pay for: the cards with a green edge."


def _other(g, pid, d):
    me, foe, k = g.p[pid], g.p[1 - pid], d["kind"]
    if k == "mulligan":
        n = sum(1 for i in me.hand if g.cards[i]["kind"] == "Site")
        yield "mulligan", "This is your first hand, with %s. Two to four is what you want. %s" % (_n(n, "Site") if n else "no Site at all", "Keep it." if 2 <= n <= 4 else "I'd draw again." if n < 2 else "It's playable, but slow.")
    elif k == "yesno":
        yield "yesno", "Three of your five Stockpile cards are rolled for you. These cost more Keys than you have, so you may roll them again, once."
    elif k == "attackers":
        yield "attackers", "Click everybody who should go. Whoever attacks is spent, and can't block when %s come back at you. One or two at home is never a mistake." % foe.name
    elif k == "at_icon":
        yield "at_icon", "You may send some of them at their Icon. If it falls, it never comes back, and their Citadel can't Stand without it. It strikes back at one of you."
    elif k == "icon_hits":
        yield "icon_hits", "They came for your Icon, and it strikes back. Choose whom."
    elif k == "block":
        yield "block", "%s attack. Each line says who would fall if you block that way. Nobody has to: you have %d Life, and it's there to be used." % (foe.name, me.life)
        if me.life <= 12:
            yield "low", "You're at %d Life. Now it's worth losing somebody to stop a big one." % me.life
    elif k == "respond":
        yield "respond", "You can act before the blows land. Doing nothing is a fine answer: press Enter."
    elif k == "counter":
        yield "counter", "They are casting something, and you hold a card that can stop it. Save it if this one doesn't hurt."
    elif k == "discard" and "discard down to" not in d["prompt"]:      # by hand: Lantern Carrier's own discard was told as the hand limit
        yield "let_go", "Let go of a card. Choose one you can't pay for soon, or a spare Site once you have five or six of them."
    elif k == "discard":
        yield "discard", "Seven cards is the most you can hold when your turn ends. Let go of whatever you can't pay for soon."
    elif k == "dig":
        yield "dig", "Dig lets you look at the top of your deck. Click what you don't want, and it goes to the bottom."
    elif k == "scrounge" and "Scrounge" in d["prompt"]:
        yield "scrounge", "Scrounge: you may take a Gear or a Site from what you see. The rest goes to the bottom."
    elif k == "target":
        yield "target", "Choose who it's for. Point at a card to read it before you decide."


def after(g):
    """What to do next, on the end page of a first game."""
    won = g.over["winner"] == 0
    return ("That's the whole game, and you've won it. " if won else "You lost this one, and you've seen the whole game. ") + (
        "Next, take the story: seven Chiefs on one road, and it starts gently. Or pick another faction. Each of the eight wins its own way.")


def tip(g, pid, seen):
    d = g.pending
    if d is None or g.over or d["pid"] != pid:
        return None
    for key, words in (_main if d["kind"] == "main" else _other)(g, pid, d):
        if key not in seen:
            return key, C.shown(words)
    return None

"""RADFALL: the Card Game - the text table. Works on any Python 3.8 or later with nothing else installed.

    python play_text.py                    the welcome, then a game against the rival
    python play_text.py --story            the story: seven Chiefs on one road (it is kept, and goes on where you left it)
    python play_text.py --hotseat          two players, one keyboard
    python play_text.py --you hollow --rival road --seed 7 --difficulty thick --dice game
    python play_text.py --moves file.txt   replay answers from a file (one a line), then carry on by hand
    python play_text.py --moves file.txt --stop   replay and stop when the file runs out

Your game is kept after every answer; the next start offers to go on with it (not with --moves or --you).
At any question: a number picks, 'e' ends the turn or says no, 'f' starts the Fight, 'c 3' reads card 3 in full, 'h' reads your hand and says why a card can't be played, 'auto' hands your seat to the bot, 't' shows the table, 'l' the last lines of the log, 'q' quits.
"""
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from radfall import cards as C, engine as E, bots as B, explain as X, saves as S, story as T, coach as K, wall as WALL

DIFF = [("story", "Story-heavy", "35 Life, one free mulligan, and a rival that takes it easy."),
        ("thick", "In the thick of it", "30 Life. The rival plans its fights."),
        ("master", "Master", "25 Life, and a rival that saves up to cancel your cards.")]


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


class Feed:
    def __init__(self, path, stop):
        self.lines = [l.strip() for l in open(path, encoding="utf-8") if l.strip() and not l.startswith("#")] if path else []
        self.stop = stop
        self.typed = []

    def get(self, prompt):
        if self.lines:
            a = self.lines.pop(0)
            if a == "-":                                 # a line holding only "-" is a blank answer (Enter): "none", "keep them all"
                a = ""
            print(prompt + a)
        elif self.stop:
            raise EOFError
        else:
            a = input(prompt).strip()
        self.typed.append(a)
        return a


def cost_words(c, factions):
    k = c["cost"]
    bits = ([str(k["generic"])] if k.get("generic") else []) + ["%s%s" % ("%d " % n if n > 1 else "", factions.get(f, {}).get("resource", f)) for f, n in k.get("pips", {}).items()]
    return " + ".join(bits)


def card_text(c, factions):
    cost = cost_words(c, factions)
    if c.get("vault"):
        k = c["cost"].get("keys", 1)
        cost = "%d Key%s" % (k, "" if k == 1 else "s")
    head = "%s  [%s]  %s  %s" % (c["name"], cost or "no cost", c["type"], "/".join(c["factions"]) or "no faction")
    if "power" in c:
        head += "  %s/%s" % (c["power"], c["toughness"])
    out = [head]
    if c.get("show"):
        out += ["  " + l for l in c["show"].split("\n")]
    if c.get("flavor"):
        out.append("  ~ " + c["flavor"])
    un = C.unsupported_bits(c)
    if un:
        out.append("  (the table does not carry out yet: " + C.shown(C.table_words("; ".join(un))) + ")")
    out += ["  * " + l for l in X.keyword_notes(c)]
    return "\n".join(out)


def table(g, pid):
    out = []
    for q in (1 - pid, pid):
        pl = g.p[q]
        out.append("%s%s  Life %d  Rads %d/10  Keys %d  Debt %d  Reckoning taken %d/15  hand %d  deck %d%s%s" % (
            pl.name, " (to decide)" if q == pid else "", pl.life, pl.rads, pl.keys, pl.debt, pl.reck, len(pl.hand), len(pl.deck),
            ("  Shards %d" % pl.shards) if pl.shards else "", ("  %s waiting: " % C.shown("Echo") + ", ".join(ec["card"]["name"] for ec in pl.echoes)) if pl.echoes else ""))
        cit = ", ".join("%s: %s" % (E.SLOT_NAME[s], g.cards[st["id"]]["name"]) for s, st in pl.cit.items() if st["state"] == "zone" and not (s == "icon" and pl.icon_cast))
        ground = ", ".join(g.cards[i]["name"] for i in pl.ground.values() if i)
        out.append("  Citadel: " + (cit or "empty") + ((" | Ground: " + ground) if ground else ""))
        sites = [x for x in g.mine(q) if x.kind == "Site"]
        ready = sum(1 for x in sites if not x.tapped)
        out.append("  Sites: %d (%d ready)%s" % (len(sites), ready, "  Scrap tokens: %d" % sum(1 for x in g.mine(q) if x.name == "Scrap" and x.token) if any(
            x.name == "Scrap" and x.token for x in g.mine(q)) else ""))
        for l, _ in X.side_notes(g, pid, q):
            out.append("  * " + l)
        for x in g.mine(q):
            if x.kind in ("Site", "Token") or x.att is not None:
                continue
            tag = (" <%s>" % E.SLOT_NAME[x.slot]) if x.slot else ""
            out.append("    " + g.describe(x) + tag + (" [Road-weary]" if g.weary(x) else ""))
        if q == pid:
            out.append("  Stockpile: " + (", ".join("%s (%d)" % (g.cards[v["id"]]["name"], g.cards[v["id"]]["cost"].get("keys", 1)) for v in pl.vault if not v["used"]) or "empty")
                       + ("  (%s)" % g.stockpile_shut(q) if g.stockpile_shut(q) else ""))
            out.append("  Hand: " + (", ".join(g.cards[c]["name"] for c in pl.hand) or "empty"))
            want = X.citadel_missing(g, pid)
            if want and len(want) <= 4 and not any("lost for good" in w for w in want):
                out.append("  The Citadel Stands still wants: " + ", ".join(want))
    out += ["  !! " + l for l, bad in X.clock_notes(g, pid)]
    return "\n".join(out)


def welcome(feed, decks, story=False):
    print("=" * 72)
    print("RADFALL: the Card Game")
    print("Welcome in. Pull up a crate. Sixty cards, one Citadel, and a wasteland")
    print("that glows a little more each year.")
    print("=" * 72)
    print("\nHow do you want it?")
    for i, (_, name, blurb) in enumerate(DIFF, 1):
        print("  %d. %s: %s" % (i, name, blurb))
    if not story:
        print("  4. New here? Your first game: a friendly deal, with a short tip the first time each thing comes up")
    a = feed.get("> ")
    if a == "4" and not story:
        return None
    diff = DIFF[int(a) - 1][0] if a in ("1", "2", "3") else "thick"
    print("\nWho rolls the dice?")
    print("  1. I roll my own and tell you what they show")
    print("  2. The game rolls them")
    dice = "own" if feed.get("> ") == "1" else "game"
    keys = sorted(decks, key=lambda k: (k.startswith("pair-"), k))      # the pairs come after the eight
    print("\nPick your Citadel:")
    for i, k in enumerate(keys, 1):
        d = decks[k]
        print("  %d. %s  (Chief: %s)" % (i, C.deck_name(d), d["chief_name"]))
    a = feed.get("> ")
    you = keys[int(a) - 1] if a.isdigit() and 1 <= int(a) <= len(keys) else keys[0]
    if story:
        return diff, dice, you, "story"
    print("\nAnd the rival's:")
    a = feed.get("> (number, Enter for a surprise, or s for the story: seven Chiefs on one road) ")
    if a.lower() == "s":
        return diff, dice, you, "story"
    rival = keys[int(a) - 1] if a.isdigit() and 1 <= int(a) <= len(keys) else None
    return diff, dice, you, rival


def play(g, feed, fac, hot=False, shown=0, name=None, extra=None, tips=None):
    """One game at the text table, to its end. name: the file it is kept in, or None. Returns 0, or 1 when the player left the table."""
    last_pid = None
    auto = False
    if tips is not None:
        extra = dict(extra or {}, view=dict((extra or {}).get("view") or {}, tips=tips))      # the same list, so what has been said is kept with the game
    while g.pending is not None:
        d = g.pending
        pid = d["pid"]
        if not g.p[pid].human or auto:
            g.answer(B.choose(g))
            continue
        for l in g.log[shown:]:
            print(l)
        shown = len(g.log)
        if name:
            S.save(g, extra, name)
        if hot and pid != last_pid:
            print("\n>>> %s to decide. <<<" % g.p[pid].name)
        last_pid = pid
        if d["kind"] in ("main", "attackers", "block"):
            print()
            print(table(g, pid))
        if d.get("show") and d["kind"] in ("yesno", "look", "scrounge", "dig"):
            print()
            for c in d["show"]:
                print(card_text(c, fac))
        print("\n" + d["prompt"] + (":" if not d["prompt"].endswith("?") else ""))
        for l in (X.block_notes(g, pid) if d["kind"] == "block" else X.debt_notes(g, pid) if d["kind"] == "debt" else X.blows(g) if d["kind"] == "respond" and g.phase == "fight" and (g.blocks_set or g.turn == pid)
                  else X.attack_notes(g, pid, [o["uid"] for o in d["options"]]) if d["kind"] == "attackers" else X.icon_notes(g, pid, []) if d["kind"] == "at_icon" else []):
            print("  " + ("(all of them) " if d["kind"] == "attackers" and l[:1].isdigit() else "") + l)
        for i, o in enumerate(d["options"], 1):
            more = ""
            if o.get("tag") == "block" and g.perm(o["attacker"]) is not None and g.perm(o["uid"]) is not None:
                more = ": " + X.block_words(g, g.perm(o["attacker"]), g.perm(o["uid"]))
            if o.get("tag") == "x" and d["kind"] == "x":
                more = ": " + X.x_words(g, pid, o["value"])
            if d["kind"] == "search":
                more = X.in_the_deck(o["card"], cost_words(o["card"], g.factions))
            more = more or X.relic_words(g, pid, o)
            if X.ends_you(g, pid, o):
                more = ". " + X.ends_you(g, pid, o)
            print("  %d. %s%s" % (i, o["label"].replace("(1 Rads", "(1 Rad"), more))
        t = K.tip(g, pid, tips) if tips is not None else None
        if t:
            tips.append(t[0])
            print("\n" + textwrap.fill("%s: %s" % (K.VOICE, t[1]), 76, subsequent_indent="  "))
        while True:
            hint = ("numbers with spaces, a for all, or Enter for none" if d["kind"] in ("attackers", "at_icon") else "numbers with spaces, or Enter for none") if d["multi"] else "number"
            a = feed.get("> (%s) " % hint)
            if a == "q":
                print("You leave the table." + (" Your game is kept." if name else ""))
                return 1
            if a == "t":
                print(table(g, pid))
                continue
            if a == "l":
                print("\n".join(g.log[-15:]))
                continue
            if a == "e":                      # end the turn, or say no, whichever this question offers
                i = next((i for i, o in enumerate(d["options"]) if o.get("tag") in ("end", "pass")), None)
                if d["multi"]:
                    g.answer([])
                    break
                if i is not None:
                    g.answer(i)
                    break
                continue
            if a == "auto":                   # hand your seat to the bot for the rest of the game
                auto = True
                print("The bot takes your seat from here.")
                break
            if a == "h":                      # read your whole hand, castable or not
                for cid in g.p[pid].hand:
                    print(card_text(g.cards[cid], fac))
                    for l in [X.why_not(g, pid, g.cards[cid])] + X.cost_notes(g, pid, g.cards[cid]):
                        if l:
                            print("  > " + l)
                continue
            if a == "f":
                i = next((i for i, o in enumerate(d["options"]) if o.get("tag") == "fight"), None)
                if i is not None:
                    g.answer(i)
                    break
                print("No fight to start here.")
                continue
            if a.startswith("c"):
                n = a[1:].strip()
                if n.isdigit() and 1 <= int(n) <= len(d["options"]):
                    o = d["options"][int(n) - 1]
                    c = o.get("card") or (g.perm(o["uid"]).card if o.get("uid") and g.perm(o["uid"]) else None)
                    print(card_text(c, fac) if c else "No card on that line.")
                continue
            if a == "a" and d["kind"] in ("attackers", "at_icon"):
                g.answer(list(range(len(d["options"]))))
                break
            if d["multi"]:
                parts = a.replace(",", " ").split()
                if all(p.isdigit() and 1 <= int(p) <= len(d["options"]) for p in parts):
                    g.answer(sorted({int(p) - 1 for p in parts}))
                    break
            elif a.isdigit() and 1 <= int(a) <= len(d["options"]):
                g.answer(int(a) - 1)
                break
            print("Pick from the list.")
    for l in g.log[shown:]:
        print(l)
    w = g.over
    earned = WALL.note_game(g, "story" if tips is not None else None, ((extra or {}).get("view") or {}).get("chapter", [0, None])[1]) if name else []
    if name:
        S.clear(name)
    if tips is not None:
        print("\n" + textwrap.fill("%s: %s" % (K.VOICE, K.after(g)), 76, subsequent_indent="  "))
    print("\n" + "=" * 72)
    print("%s. %s" % (C.shown(w["why"]), C.many("%s wins" % g.p[w["winner"]].name) if w["winner"] is not None else "Nobody wins"))
    print("RESULT: %s" % (g.p[w["winner"]].name if w["winner"] is not None else "draw"))
    for m in earned:
        print("New on the wall: %s" % m)
    return 0


def tell(feed, cards, fac, decks, hand=None):
    """The story, page by page, and its games. hand: (diff, dice, you) for a new one; None goes on with the one that was left."""
    st = T.Story.kept(cards, fac, decks) if hand is None else None
    if st is None:
        diff, dice, you = hand
        st = T.Story(cards, fac, decks).begin(you, diff, dice, int(arg("--seed", "0")) or int.from_bytes(os.urandom(3), "big"))
        S.clear("story_table")
    while True:
        p = st.page()
        st.save()
        earned = WALL.note_story(st) if st.s["page"] in ("end", "after") else []
        print("\n" + "-" * 72 + "\n%s%s\n\n%s" % (p["kicker"], "   (%s)" % p["note"] if p.get("note") else "", p["title"].upper()))
        for q in ([p["place"]] if p.get("place") else []) + p["paras"] + [w for _, w in p.get("rows", [])] + ([p["more"]] if p.get("more") else []):
            print("\n" + textwrap.fill(q, 76))
            if q.startswith("You've learned"):
                for k in st.known():                         # what the Chief has learned, and what it does
                    print("  %s: %s" % (k["name"], k["does"]))
        for i in p["cards"]:
            print("\n" + card_text(cards[i], fac))
        print("".join("\nNew on the wall: %s" % m for m in earned))
        for i, o in enumerate(p["opts"], 1):
            print("  %d. %s%s" % (i, o["label"], "  (%s)" % o["sub"] if o.get("sub") else ""))
        a = feed.get("> ")
        if a == "q":
            print("Your place in the story is kept.")
            return 0
        if a == "" and len(p["opts"]) == 1:
            a = "1"
        if not a.isdigit():
            continue
        what = st.choose(int(a) - 1)
        if what == "home":
            st.save()
            return 0
        if what == "deal":
            d, here = st.deal(), [st.s["seed"], st.s["at"], st.s["tries"]]
            left, g = S.peek("story_table"), None
            if left is not None and (left.get("view") or {}).get("chapter") == here:
                g, why = S.rebuild(left, cards, fac)
                if g is None:
                    print(T.LOST)
            if g is None:
                fa, fb = C.deck_name(d["you"]), C.deck_name(d["rival"])
                g = E.Game(d["you"], d["rival"], names=(fa, fb) if fa != fb else (fa + " One", fb + " Two"), humans=(True, False), seed=d["seed"], difficulty=d["difficulty"], dice=d["dice"],
                           cards=cards, factions=fac, terms=d["terms"])
            if play(g, feed, fac, name="story_table", extra={"view": {"chapter": here}}):
                return 0
            st.finished(g.over["winner"] == 0, g.round_no())
            st.save()
            S.clear("story_table")


def show_wall():
    """What you've won, in words: python play_text.py --wall"""
    d, b = WALL.load(), WALL.book()
    print("%s\n%s\n" % (b["title"].upper(), textwrap.fill(b["text"], 76)))
    for f, row in sorted(WALL.tally(d).items()):
        print("  %-14s %s" % (C.shown(f), ", ".join("%d %s" % (row[k], w) for k, w in (("story", "story-heavy"), ("thick", "in the thick of it"), ("master", "on Master")) if row.get(k))))
    print() if WALL.tally(d) else print("  %s\n" % b["empty"])
    for m in WALL.marks(d):
        print("  [%s] %s%s: %s" % ("x" if m["got"] else " ", m["name"], "" if m["of"] == 1 else " (%d of %d)" % (m["have"], m["of"]), m["done"] if m["got"] else m["how"]))
    return 0


def main():
    if "--wall" in sys.argv:
        return show_wall()
    cards = C.load_cards()
    fac = C.derive_factions(cards)
    trouble = []
    decks = C.load_decks(cards, fac, trouble)
    for l in trouble:
        print(l)
    every = dict(decks, **C.load_pairs(cards, trouble))      # two factions working together; the story is walked with one
    for d in every.values():
        d["chief_name"] = cards[d["citadel"]["chief"]]["name"]
    feed = Feed(arg("--moves"), "--stop" in sys.argv)
    hot = "--hotseat" in sys.argv
    keeping = not arg("--moves") and not arg("--save-moves")           # a replay or a test must not touch the game you left
    try:
        if "--story" in sys.argv:
            hand = (arg("--difficulty", "thick"), arg("--dice", "game"), arg("--you")) if arg("--you") else None
            if hand is None and T.Story.kept(cards, fac, decks) is None:
                hand = welcome(feed, decks, story=True)[:3]
            return tell(feed, cards, fac, decks, hand)
        g, tips = None, None
        left = S.peek() if keeping and not arg("--you") else None
        if left is not None:
            print("\nYou left a game: %s against %s, round %s. Go on with it?" % (left["names"][0], left["names"][1], left.get("round", "?")))
            print("  1. Go on\n  2. Deal a new one (it replaces the one you left)")
            if feed.get("> ") != "2":
                g, why = S.rebuild(left, cards, fac)
                print(why or "\nWhere you left it. The last of the log:")
        if g is not None:
            hot = all(p.human for p in g.p)
            names = tuple(p.name for p in g.p)
            tips = (left.get("view") or {}).get("tips")
        elif arg("--you"):
            diff, dice, you, rival = arg("--difficulty", "thick"), arg("--dice", "game"), arg("--you"), arg("--rival")
        else:
            if T.Story.kept(cards, fac, decks) is not None:
                print("\nYou have a story on the road. To go on with it: python play_text.py --story")
            hand = welcome(feed, every)
            if hand is None:
                diff, dice, you, rival, tips = K.FIRST["diff"], K.FIRST["dice"], K.FIRST["you"], K.FIRST["rival"], []
            else:
                diff, dice, you, rival = hand
            if rival == "story" and you not in decks:
                print("\nThe story is walked with one faction. You start as %s." % every[you]["faction"])
                you = next(k for k in decks if decks[k]["faction"] == every[you]["faction"])
            if rival == "story":
                return tell(feed, cards, fac, decks, (diff, dice, you))
        shown = 0
        if g is not None:
            shown = max(0, len(g.log) - 12)
        else:
            import random
            seed = int(arg("--seed", "0")) or (random.choice(K.SEEDS) if tips is not None else int.from_bytes(os.urandom(3), "big"))
            if rival is None:
                rival = random.Random(seed).choice([k for k in sorted(decks) if k != you] or [you])
            fa, fb = C.deck_name(every[you]), C.deck_name(every[rival])
            names = (fa, fb) if fa != fb else (fa + " One", fb + " Two")
            g = E.Game(every[you], every[rival], names=names, humans=(True, hot), seed=seed, difficulty=diff, dice=dice, cards=cards, factions=fac)
            print("\nSeed %d. %s against %s. %s.\n" % (seed, names[0], names[1], "Two players, one keyboard" if hot else "You are " + names[0]))
        play(g, feed, fac, hot, shown, "table" if keeping else None, tips=tips)
    except EOFError:
        print("\n(the moves file ran out; stopping here)")
    finally:
        if arg("--save-moves"):
            with open(arg("--save-moves"), "w", encoding="utf-8") as f:
                f.write("\n".join(feed.typed) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

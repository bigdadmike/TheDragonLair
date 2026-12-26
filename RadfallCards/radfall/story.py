"""RADFALL: the Card Game - the story: seven Chiefs on one road, one game each (0.4.23, Duet).

The rules file has promised it since v0.3 (2b, Modes: "Story vs AI, an Act-by-Act wasteland campaign with a Chief per chapter").
Every word and every number is in data/story.json; this file only turns the pages. It draws nothing and asks nothing: page() says
what is on the page now, choose(i) takes an answer, and the window and the text table both show the same pages.

A page: {"kicker", "title", "paras", "pic" (a card id), "note", "opts": [{"label", "sub", "card"}], "cards": [ids to show large]}
choose() returns "deal" when a game has to be played: deal() gives everything the engine needs, and finished(won, turns) takes the result.
"""
import json
import os
import random

from . import cards as C, saves as S

FORMAT = 1
WORDS = ["nothing", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
         "sixteen", "seventeen", "eighteen", "nineteen", "twenty"] + ["twenty-" + w for w in ("one", "two", "three", "four", "five", "six", "seven", "eight", "nine")] + ["thirty"]
RARE = ({"C": 1, "U": 6, "R": 3}, {"U": 3, "R": 5, "M": 2}, {"U": 1, "R": 5, "M": 4})      # what turns up in each act


# Stand-in lines by Duet, for Shakespeare to put right.
JOIN_ASK = "They've pulled their carts in beside yours, and nobody asked them to pull them out again. You can put both your peoples in one deck, and change your mind any evening on the road."
JOIN_SAY = "It takes an evening, a lot of rope and two arguments about soup. By morning nobody can say which carts are yours and which are %s's."
PART_SAY = "The carts sort themselves out before breakfast. They still travel beside you, and they still share the soup."


def load():
    with open(os.path.join(C.DATA, "story.json"), encoding="utf-8") as f:
        return json.load(f)


def number(n):
    return WORDS[n] if 0 <= n < len(WORDS) else str(n)


def days_words(n):
    return "%s day%s" % (number(n), "" if n == 1 else "s")


def both(bits):
    """"a", "a and b", "a, b and c"."""
    return bits[0] if len(bits) == 1 else ", ".join(bits[:-1]) + " and " + bits[-1]


def add(a, b):
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = out.get(k, [] if isinstance(v, list) else 0) + v
    return {k: v for k, v in out.items() if v}


def terms_words(who, t, start="starts with"):
    """"You start with 3 more Life and 1 fewer Key." or ""."""
    bits = []
    for k, one, many in (("life", "Life", "Life"), ("keys", "Key", "Keys"), ("rads", "Rad", "Rads")):
        n = t.get(k, 0)
        if n:
            bits.append("%d %s %s" % (abs(n), "more" if n > 0 else "less" if k == "life" else "fewer", one if abs(n) == 1 else many))
    return "%s %s %s." % (who, start, both(bits)) if bits else ""


LOST = "The cards or the rules have changed since you left the game in this chapter, so it can't be picked up. Nothing else is lost: you play this chapter's game again from the start."


class Story:
    def __init__(self, cards, factions, decks, state=None, book=None):
        self.cards, self.factions, self.decks = cards, factions, decks
        self.book = book or load()
        self.n = self.book["numbers"]
        self.s = state
        self._pairs = None

    # ---------- starting, keeping ----------
    def begin(self, key, diff, dice, seed):
        deck = self.decks[key]
        mine = self.group(deck["faction"])
        order = [f for f in self.book["order"] if f != mine]
        self.s = {"format": FORMAT, "key": key, "deck": self.plain(deck), "diff": diff, "dice": dice, "seed": seed, "order": order[-7:], "at": 0, "days": self.n["days"],
                  "met": {}, "sides": [], "jobs": [], "bag": {}, "flags": [], "todo": [], "log": [], "drawn": 0, "tries": 0, "page": "intro", "said": None, "way": None, "offer": None}
        return self

    @staticmethod
    def plain(deck):
        return {k: (list(v) if isinstance(v, (list, tuple, set)) else dict(v) if isinstance(v, dict) else v) for k, v in deck.items()
                if k in ("faction", "factions", "citadel", "gate", "well", "vault_chosen", "main", "key", "name")}

    def group(self, faction):
        return self.factions.get(faction, {}).get("group") or C.fac_id(self.factions, faction)

    def record(self):
        return dict(self.s, game="RADFALL the Card Game, the story")

    def save(self):
        try:
            S.write_json(S.path("story"), self.record(), keep=S.path("story.bak"))
            return True
        except OSError:
            return False

    @classmethod
    def kept(cls, cards, factions, decks):
        """The story left on the disk, or None. A card that a newer card file no longer has is quietly replaced by one from the starter deck."""
        for p in (S.path("story"), S.path("story.bak")):
            try:
                with open(p, encoding="utf-8") as f:
                    d = json.load(f)
                if d.get("format") != FORMAT:
                    continue
                st = cls(cards, factions, decks, state=d)
                st.mend_deck()
                st.page()
                return st
            except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
                continue
        return None

    def mend_deck(self):
        if self.s.get("own") and any(i not in self.cards for i in self.s["deck"]["main"] + list(self.s["deck"]["citadel"].values()) + [self.s["deck"].get("gate"), self.s["deck"].get("well")] if i):
            self.part()                                      # the joined deck names a card that is gone: back to their own people's
        d = self.s["deck"]
        base = next((k for k in self.decks.values() if k["faction"] == d["faction"] and not k.get("key", "").startswith("my-")), None)
        gone = [i for i in d["main"] + list(d["citadel"].values()) + [d.get("gate"), d.get("well")] if i and i not in self.cards]
        if gone:
            if base is None:
                raise ValueError("no deck to mend from")
            for k in ("citadel", "gate", "well", "vault_chosen"):
                d[k] = self.plain(base).get(k)
            spare = [i for i in base["main"]]
            d["main"] = [i if i in self.cards else spare[n % len(spare)] for n, i in enumerate(d["main"])]
        off = [i for i in (self.s.get("offer") or []) if i not in self.cards]
        if off:
            self.s["offer"] = [i for i in self.s["offer"] if i in self.cards]

    # ---------- where things stand ----------
    @property
    def fac(self):
        return self.s["order"][min(self.s["at"], len(self.s["order"]) - 1)]

    @property
    def chapter(self):
        return self.book["chapters"][self.fac]

    @property
    def last(self):
        return self.s["at"] == len(self.s["order"]) - 1

    def act(self, at=None):
        at, n = self.s["at"] if at is None else at, 0
        for i, (_, many) in enumerate(self.book["acts"]):
            n += many
            if at < n:
                return i
        return len(self.book["acts"]) - 1

    def friends(self):
        return [f for f in self.s["order"] if self.s["met"].get(f, {}).get("how") == "share"]

    def rival_key(self, f=None):
        f = f or self.fac
        return next((k for k, d in self.decks.items() if self.group(d["faction"]) == f and not k.startswith("my-")), None) or f

    def chief(self, f):
        return self.cards[self.decks[self.rival_key(f)]["citadel"]["chief"]]

    def place(self):
        """The Glassfall's own card, for the pages that stand at its rim."""
        return self.book["reveal"].get("pic") if self.book["reveal"].get("pic") in self.cards else None

    def voice(self):
        n = self.s["days"]
        return "The voice has stopped." if n < 0 else "Tonight the voice says nothing. It's now." if n == 0 else "The voice says %s." % number(n)

    def short(self):
        """One line for the welcome: where the story stands."""
        if self.s["page"] in ("end", "after"):
            return "It's told. Read how it ended."
        return "Chapter %d of %d: %s." % (self.s["at"] + 1, len(self.s["order"]), self.chapter["title"])

    # ---------- the game of a chapter ----------
    def terms(self):
        way = self.chapter["ways"][self.s["way"]]
        you, rival = add(add(way.get("you", {}), self.s["bag"]), self.learned("give")), dict(way.get("rival", {}))
        if self.last:
            you = add(you, {"life": self.friend_life * len(self.friends())})
            b = self.beside()
            if b.get("do"):
                you = add(you, {"once": [{"name": b["name"], "say": b["word"], "do": b["do"]}]})
            rival = add(rival, {"life": self.n["last_life"]})
        if self.easy():
            rival["brain"] = "story"
            if self.s["diff"] != "story":
                rival["wakes"] = self.n.get("wakes", 10)      # and from this round on it plays as it does everywhere else
        return [you, rival]

    def beside(self):
        """Who took the chair beside you for the last game (0.4.33): their block of the book, the empty chair's, or {} when nobody was asked."""
        f = self.s.get("beside")
        return {} if f is None else self.book["beside"]["who"].get(f, self.book["beside"]["empty"])

    def easy(self):
        """The first Chiefs on the road play an easy-going game, except on Master: by hand, Raiders in full cry were a wall at the very start."""
        return self.act() < self.n["easy_acts"] and self.s["diff"] != "master"

    def deal(self):
        """What the engine needs for this chapter's game."""
        s = self.s
        rk = self.rival_key()
        return {"you": s["deck"], "rival": self.decks[rk], "rival_key": rk, "seed": (s["seed"] * 101 + s["at"] * 13 + s["tries"]) % (1 << 24), "difficulty": s["diff"], "dice": s["dice"], "terms": self.terms()}

    def finished(self, won, turns=0):
        s = self.s
        s["tries"] += 1
        s["turns"] = turns
        s["page"] = "won" if won else "lost"

    # ---------- one deck, two peoples (0.4.28) ----------
    @property
    def pairs(self):
        if self._pairs is None:
            self._pairs = C.load_pairs(self.cards)
        return self._pairs

    def mine(self):
        """The deck of the player's own people, also while two peoples share one."""
        return self.s.get("own") or self.s["deck"]

    def could_join(self):
        """The Chiefs who came along and whose people can share a deck with the player's: (their faction, the pair's key)."""
        return [(f, k) for f, k in ((f, self.pair_with(f)) for f in self.friends()) if k]

    def pair_with(self, f):
        """The key of the ready-made pair of the player's people and this Chief's, or None."""
        me = self.mine()
        if len(me.get("factions") or [me["faction"]]) > 1:   # it already is two peoples
            return None
        two = sorted([me["faction"], self.decks[self.rival_key(f)]["faction"]])
        return next((k for k, d in self.pairs.items() if sorted(d["factions"]) == two), None)

    def bring(self, deck, ids):
        """Puts cards the player has won into a deck, each in the place of the plain card nearest to it in cost. Returns the ones that found a place."""
        m, came = deck["main"], []
        won = set(ids) | set(self.s.get("gained") or [])     # nothing the player has won makes room for another (NetRunner, 0.4.28)
        may = {deck["faction"]} | set(deck.get("factions") or [])
        for i in ids:
            c = self.cards.get(i)
            if c is None or not set(c["factions"]) <= may or i in deck["citadel"].values() or m.count(i) >= (1 if c["type"] == "Legend" else 2):
                continue
            spare = [x for x in sorted(set(m)) if self.cards[x]["kind"] != "Site" and x not in won]
            if spare:
                m[m.index(min(spare, key=lambda x: (self.cards[x]["factions"] != c["factions"], abs(C.mv(self.cards[x]) - C.mv(c)), -m.count(x), x)))] = i
                came.append(i)
        return came

    def join(self, key):
        """From now on the player's people and a friend's play one deck. Their own is kept, for the way back."""
        s = self.s
        if not s.get("own"):
            s["own"], s["fresh"] = s["deck"], []
        s["deck"] = self.plain(self.pairs[key])
        return self.bring(s["deck"], s.get("gained") or [])

    def part(self):
        """Back to the deck of their own people, with what was won meanwhile."""
        s = self.s
        s["deck"] = s.pop("own")
        return self.bring(s["deck"], s.pop("fresh", None) or [])

    def two_words(self, key):
        """Both peoples' names, the player's own first."""
        me = self.mine()["faction"]
        return " and ".join(sorted(self.pairs[key]["factions"], key=lambda f: f != me))

    # ---------- what the Chief has learned (0.4.30) ----------
    @property
    def trades(self):
        """Five for everybody, and what your own people know (0.4.32)."""
        own = (self.book["learn"].get("own") or {}).get(self.s["key"])
        return self.book["learn"]["trades"] + ([dict(own, key="own")] if own else [])

    def ranks(self, key):
        """How many abilities of this trade the player has."""
        return (self.s.get("skills") or []).count(key)

    def known(self):
        """The abilities learned so far, in the order they were learned."""
        out, seen = [], {}
        for k in self.s.get("skills") or []:
            seen[k] = seen.get(k, 0) + 1
            out.append(next(t for t in self.trades if t["key"] == k)["ranks"][seen[k] - 1])
        return out

    def learned(self, what):
        """Everything of one sort they add up to: "give" for the games, "road" for the way between."""
        out = {}
        for a in self.known():
            out = add(out, a.get(what))
        return out

    def could_learn(self):
        """The next ability of each trade that isn't finished: (trade, its ability, how many of it are learned)."""
        return [(t, t["ranks"][self.ranks(t["key"])], self.ranks(t["key"])) for t in self.trades if self.ranks(t["key"]) < len(t["ranks"])]

    def owed(self):
        """One for every chapter won, also in a story begun before there were any. Not after the last one: there is nothing left to use it on."""
        won = sum(1 for m in self.s["met"].values() if m["how"] in ("share", "toll"))
        return self.s["at"] < len(self.s["order"]) and won > len(self.s.get("skills") or []) and bool(self.could_learn())

    def learn(self, key):
        s = self.s
        s.setdefault("skills", []).append(key)
        a = self.known()[-1]
        s["days"] += (a.get("road") or {}).get("days", 0)
        s["log"].append("You learned: %s." % a["name"])

    @property
    def friend_life(self):
        return self.n["friend_life"] + self.learned("road").get("friend_life", 0)

    def need_for(self, about=None):
        """What a d20 on the road has to show, for a roll about "hands", "heart" or "wits"."""
        return self.n["roll"] - self.learned("road").get("roll", 0) - self.knack(about)

    @property
    def need(self):
        """The same for the roll on the page, or for any roll."""
        return self.need_for(self.errand()["do"][self.s["doing"]].get("roll") if self.s["page"] in ("roll", "again") else None)

    def helped(self):
        """Why it's lower than for most, in words (0.4.31 by hand: it asked for 9, and nothing said that was the ability at work)."""
        got = [a["name"] for a in self.known() if a.get("road", {}).get("roll")]
        why = ["\"%s\"" % got[0]] if got else []
        about = self.errand()["do"][self.s["doing"]].get("roll")
        if self.knack(about):
            why.append("%s, because this one is about %s" % (self.filled("did")["short"], self.book["form"]["about"][about]))
        return " For most people it's %d: the rest is %s." % (self.n["roll"], both(why)) if why else ""

    # ---------- who you were before (0.4.31) ----------
    def filled(self, key):
        """What the form says under one of its three questions, or None. A story begun before there was a form has none."""
        i = (self.s.get("form") or {}).get(key)
        return next(a for a in self.book["form"]["asks"] if a["key"] == key)["ways"][i] if i is not None else None

    def knack(self, about):
        w = self.filled("did")
        return w["knack"].get(about, 0) if w else 0

    def coat(self, what):
        """Is this in your coat, and not used yet?"""
        w = self.filled("coat")
        return w["give"].get(what, 0) if w and what not in self.s["form"].get("used", []) else 0

    def use(self, what):
        self.s["form"].setdefault("used", []).append(what)

    def knack_words(self, w):
        return "On the road you roll %s." % both(["%d better with %s" % (n, self.book["form"]["about"][k]) for k, n in w["knack"].items()])

    def form_words(self, w):
        return self.knack_words(w) if "knack" in w else w.get("does", "")

    def form_lines(self):
        """The filled form in short, one line for each question, and what it does."""
        low = lambda n: n[0].lower() + n[1:]
        return [("%s %s" % (a["line"] % low(self.filled(a["key"])["name"]), self.form_words(self.filled(a["key"])))).strip() for a in self.book["form"]["asks"] if self.filled(a["key"])]

    def form_page(self, base, opt):
        """The three questions, one to a page, and then all of it to sign."""
        s, f = self.s, self.book["form"]
        got = s["form"]
        n = sum(1 for a in f["asks"] if a["key"] in got)
        last = f["asks"][n - 1]["ways"][got[f["asks"][n - 1]["key"]]] if n else None
        name = (f["asks"][n - 1]["echo"] % (last["name"][0].lower() + last["name"][1:]) if f["asks"][n - 1].get("echo") else last["name"] + ".") if last else ""
        before = [("You rolled a %d. " % got["rolled"] if got.get("rolled") else "") + name + " " + last["say"]] if last else f["text"]
        base = dict(base, note="", pic=s["deck"]["citadel"]["chief"])
        if n == len(f["asks"]):
            return dict(base, kicker=f["title"], title=f["done"], paras=before + self.form_lines(),
                        opts=[opt(f["sign"]), opt(f["tear"])])
        a = f["asks"][n]
        own = s["dice"] == "own"
        return dict(base, kicker=self.book["title"], form=True, title=f["title"], paras=before + [a["ask"] + (" " + f["own"] if own else "")] + ([a["note"]] if a.get("note") else []),
                    opts=[opt(w["name"], self.form_words(w)) for w in a["ways"]] + ([] if own else [opt(f["roll"])]))

    def fill(self, i):
        """Takes an answer on the form."""
        s, f = self.s, self.book["form"]
        got = s["form"]
        n = sum(1 for a in f["asks"] if a["key"] in got)
        if n == len(f["asks"]):
            if i == 1:
                s["form"] = {}
                return
            got.pop("rolled", None)
            give = self.filled("coat")["give"]
            s["bag"] = add(s["bag"], {k: v for k, v in give.items() if k in ("life", "keys", "rads")})
            s["days"] += give.get("days", 0) - self.n["chapter"]
            s["log"] += self.form_lines()
            s["page"] = "scene"
            return
        a = f["asks"][n]
        got.pop("rolled", None)
        if i == len(a["ways"]):
            s["drawn"] += 1
            i = random.Random("%s form %s" % (s["seed"], s["drawn"])).randint(0, len(a["ways"]) - 1)
            got["rolled"] = i + 1
        got[a["key"]] = i

    # ---------- cards to win ----------
    def pool(self):
        d = self.s["deck"]
        mine = {d["faction"]} | set(d.get("factions") or [])
        cit = set(d["citadel"].values())
        return [c for c in self.cards.values() if c.get("factions") and set(c["factions"]) <= mine and not c["vault"] and c["type"] != "Icon" and c["kind"] not in ("Site", "Token")
                and c["id"] != "token" and not c.get("blank") and c["id"] not in cit and d["main"].count(c["id"]) < (1 if c["type"] == "Legend" else 2)]

    def draw_offer(self):
        s = self.s
        s["drawn"] += 1
        r = random.Random("%s offer %s" % (s["seed"], s["drawn"]))
        odds, pool, out = RARE[min(self.act(), 2)], sorted(self.pool(), key=lambda c: c["id"]), []
        many = 3 + self.coat("offer")
        if many > 3:
            self.use("offer")
        while pool and len(out) < many:
            w = [odds.get(c["rarity"], 0) / max(1, sum(1 for x in pool if x["rarity"] == c["rarity"])) for c in pool]
            c = r.choices(pool, w)[0] if sum(w) else r.choice(pool)
            pool.remove(c)
            out.append(c["id"])
        s["offer"] = out

    def could_leave(self):
        """The cards that may come out for a new one: every main-deck card but plain Sites, the cheapest first, one line each."""
        main = self.s["deck"]["main"]
        ids = sorted({i for i in main if self.cards[i]["kind"] != "Site"}, key=lambda i: (C.mv(self.cards[i]), self.cards[i]["name"]))
        return [(i, main.count(i)) for i in ids]

    # ---------- the pages ----------
    def say(self, title, paras, note="", pic=None):
        self.s["said"] = {"title": title, "paras": paras, "note": note, "pic": pic}
        self.s["page"] = "said"

    def on(self):
        """The next page that is owed, or the road."""
        s = self.s
        s["page"] = s["todo"].pop(0) if s["todo"] else "learn" if self.owed() else "road"
        if s["page"] == "card":
            self.draw_offer()
            if not s["offer"]:
                self.on()

    def gap(self):
        """What there is to do on the road before the next Chief: (kind, key, what) for the side story of the people you just met, and one job."""
        s, out = self.s, []
        if s["at"]:
            f = s["order"][s["at"] - 1]
            if f in self.book["sides"] and f not in s["sides"]:
                out.append(("side", f, self.book["sides"][f]))
        jobs = list(range(len(self.book["jobs"])))
        random.Random("%s jobs" % s["seed"]).shuffle(jobs)
        j = jobs[(s["at"] - 1) % len(jobs)] if s["at"] else None
        if j is not None and j not in s["jobs"]:
            out.append(("job", j, self.book["jobs"][j]))
        return out

    def errand(self):
        k, i = self.s["errand"]
        return (self.book["sides"] if k == "side" else self.book["jobs"])[i]

    def gets(self, get, cost=None):
        """What an errand pays, put in the bag; and in words."""
        s = self.s
        t = add({k: v for k, v in (get or {}).items() if k in ("life", "keys", "rads")}, cost)
        s["bag"] = add(s["bag"], t)
        if (get or {}).get("card"):
            s["todo"].insert(0, "card")
        words = terms_words("You", t, "start your next game with")
        if (get or {}).get("card"):
            words = words + " And there's a card in it for you." if words else "There's a card in it for you."
        return words

    def where(self):
        """Whose country this page stands in: the faction of the Chief on it, or None on the first page and after the last game."""
        p = self.s["page"]
        if p in ("intro", "form", "reveal", "last", "end", "after") or self.s["at"] >= len(self.s["order"]):
            return None
        return self.fac

    def page(self):
        s, b, p = self.s, self.book, self.s["page"]
        opt = lambda label, sub="", **k: dict({"label": label, "sub": sub}, **k)
        n, many = s["at"] + 1, len(s["order"])
        act = b["acts"][self.act()][0]
        chief = self.chief(self.fac)
        base = {"kicker": "%s. Chapter %d of %d" % (act, n, many), "note": self.voice(), "pic": chief["id"], "cards": []}
        if p == "intro":
            return dict(base, kicker=b["title"], title="A voice on the dead band", paras=b["intro"] + [b["people"].get(self.group(s["deck"]["faction"]), "")], note="",
                        pic=s["deck"]["citadel"]["chief"], opts=[opt("Get ready", "Seven Chiefs stand between you and the Glassfall. Your place is kept after every page.")])
        if p == "form":
            return self.form_page(base, opt)
        if p == "reveal":
            return dict(base, title=b["reveal"]["title"], paras=b["reveal"]["body"] + ([b["reveal"]["late"]] if s["days"] < 0 else []), pic=self.place(),
                        opts=[opt("Go on")])
        if p == "scene":
            c = self.chapter
            last = c.get("last") if self.last else None
            return dict(base, title=c["title"], place=c["place"], paras=(last or c["scene"]),
                        opts=[opt(w["label"], self.way_words(w)) for w in c["ways"]])
        if p == "beside":
            w = b["beside"]
            return dict(base, title=w["title"], place=self.chapter["place"], paras=w["text"],
                        opts=[dict(opt(self.chief(f)["name"], w["who"][f]["does"]), pic=self.chief(f)["id"]) for f in self.friends()] + [opt(w["empty"]["label"], w["empty"]["does"])])
        if p == "ready":
            c = self.chapter
            you, rival = self.terms()
            lines = [terms_words("You", you, "start with"), terms_words("The other side", rival)]
            chair = self.beside() if self.last else {}
            paras = [c["ways"][s["way"]]["say"]] + ([chair["say"]] if chair else []) + [l for l in lines if l]
            other = [a.get("table") or a["does"] for a in self.known() if a.get("give") and not set(a["give"]) & {"life", "keys", "rads"}]
            if chair.get("do"):
                other.append(chair["does"])
            if other:
                paras.append(" ".join(other + (["What works once a game has its button in your Main step%s." % (", from round three on" if you.get("once") else "")] if you.get("once") or you.get("stand") else [])))
            if self.easy() and self.s["diff"] != "story":
                paras.append(self.book["easy"])
            if self.last and self.friends():
                paras.append("%s of the Chiefs you met came with you, and each of them is worth %d Life to you today." % (number(len(self.friends())).capitalize(), self.friend_life)
                             if len(self.friends()) > 1 else "One of the Chiefs you met came with you, and that's worth %d Life to you today." % self.friend_life)
            return dict(base, title=c["title"], place=c["place"], paras=paras, opts=[opt("Deal the cards")])
        if p == "won":
            c, hard = self.chapter, self.chapter["ways"][s["way"]].get("hard")
            return dict(base, title="You won" + (" on turn %d" % s["turns"] if s.get("turns") else ""), place=c["place"], paras=c["won"],
                        opts=[opt(c["share"][0], "They come with you: %d more Life in the last game%s.%s" % (self.friend_life, ", and you can share a deck" if self.pair_with(self.fac) else "", (" It costs a day, after what you did." if not self.pair_with(self.fac) else " It costs a day.") if hard else "") if not self.last else ("They stay for the rain. It costs a day." if hard else "They stay for the rain.")),
                              opt(c["toll"][0], terms_words("You", self.n["toll"], "start your next game with") if not self.last else "They go home.")])
        if p == "lost":
            c = self.chapter
            return dict(base, title="You lost that one", place=c["place"], paras=[c["lost"]],
                        opts=[opt("Try again", "%s The same Chief, and new cards." % ("Your letter is good for one, so it costs no day." if self.coat("again") else "It costs a day.")),
                              opt("Go the long way round", "It costs two days. You get past, and nobody comes with you." if not self.last else "It costs two days, and the line comes down without you.")])
        if p == "said":
            q = s["said"]
            return dict(base, kicker=q.get("kicker", base["kicker"]), title=q["title"], paras=q["paras"], more=q.get("note", ""), pic=q.get("pic") or base["pic"], opts=[opt("Go on")])
        if p == "card":
            return dict(base, title="Pick one for your deck", paras=["You'll choose what it takes the place of next."], pic=None, cards=s["offer"],
                        opts=[opt(self.cards[i]["name"], card=i) for i in s["offer"]] + [opt("Keep the deck as it is")])
        if p == "swap":
            c = self.cards[s["taking"]]
            return dict(base, title="%s goes in. What comes out?" % c["name"], paras=[], pic=None, cards=[c["id"]],
                        opts=[opt("%s%s" % (self.cards[i]["name"], " (one of %d)" % k if k > 1 else ""), card=i) for i, k in self.could_leave()] + [opt("Go back")])
        if p == "road":
            f = s["order"][s["at"]]
            gap = self.gap()
            next_ = b["chapters"][f]
            spare = s["days"] - self.n["chapter"] * (many - s["at"])
            paras = ["Next on the road is %s: %s." % (self.chief(f)["name"], next_["place"][0].lower() + next_["place"][1:] if next_["place"].startswith("The ") else next_["place"]),
                     "Every Chief takes two days. " + ("You have %s to spare." % days_words(spare) if spare > 0 else "You have none to spare." if spare == 0 else "You won't be there in time for the start of it. It's still worth going.")]
            if s["bag"]:
                paras.append(terms_words("You", s["bag"], "start your next game with"))
            came = self.friends()
            if self.known():
                paras.append("You've learned %s thing%s from the Chiefs you've beaten." % (number(len(self.known())), "" if len(self.known()) == 1 else "s"))
            if s["at"] == self.n.get("mid", 4) and self.filled("owe"):
                paras.append(self.filled("owe")["mid"])
            paras.append("With you: %s." % both([self.chief(x)["name"].split(",")[0] for x in came]) if came else "Nobody has come with you yet." if s["at"] else "")
            return dict(base, title="On the road", paras=[x for x in paras if x], pic=self.chief(f)["id"],
                        opts=[opt("Press on", "Two days. %s" % next_["title"])] + [opt(e["title"], "%s. It costs a day." % ("The people you just met have something to ask" if k == "side" else "Something by the side of the road")) for k, _, e in gap]
                             + ([opt("Choose whose deck you play", "Now: %s. It takes no time." % self.two_words(s["deck"]["key"]) if s.get("own") else
                                     "Somebody who came with you would put your two peoples in one deck. It takes no time.")] if self.could_join() else []))
        if p == "learn":
            w = self.book["learn"]
            return dict(base, kicker="After chapter %d of %d" % (s["at"], many), title=w["title"], paras=w["text"], pic=s["deck"]["citadel"]["chief"],
                        opts=[opt("%s (%s, %d of %d)" % (a["name"], t["name"], k + 1, len(t["ranks"])), a["does"]) for t, a, k in self.could_learn()])
        if p == "join":
            j = self.could_join()
            now = s["deck"].get("key") if s.get("own") else ""
            lead = lambda d: "%s %s it.%s" % (self.cards[d["citadel"]["chief"]]["name"], "lead" if " & " in self.cards[d["citadel"]["chief"]]["name"] else "leads", " You play this one now." if d.get("key") == (now or self.mine().get("key")) else "")
            return dict(base, kicker="On the road", title="One deck, two peoples", paras=[JOIN_ASK], pic=self.pairs[j[0][1]]["citadel"]["chief"],
                        opts=[opt(self.two_words(k), lead(self.pairs[k])) for _, k in j] + [opt("Your own people alone", lead(self.mine())), opt("Go back")])
        if p == "errand":
            e = self.errand()
            return dict(base, kicker="A day on the road", title=e["title"], paras=e["text"],
                        pic=self.chief(s["errand"][1])["id"] if s["errand"][0] == "side" else None,
                        opts=[opt(o["label"], self.do_words(o)) for o in e["do"]])
        if p == "roll":
            e = self.errand()
            own = s["dice"] == "own"
            return dict(base, kicker="A day on the road", title=e["title"], paras=[e["do"][s["doing"]]["label"] + ".", "You need %d or more on a d20.%s%s" % (self.need, self.helped(), " Roll yours, and pick what it shows." if own else "")],
                        pic=self.chief(s["errand"][1])["id"] if s["errand"][0] == "side" else None,
                        opts=[opt(str(i)) for i in range(1, 21)] if own else [opt("Roll the d20")], dice=own)
        if p == "again":
            f = b["form"]
            return dict(base, kicker="A day on the road", title=self.errand()["title"], paras=["You rolled %d, and you needed %d." % (s["rolled"], self.need), f["sorry"]],
                        pic=self.chief(s["errand"][1])["id"] if s["errand"][0] == "side" else None, opts=[opt(f["rub"], "Once in the whole story."), opt(f["leave"], "You take what comes.")])
        if p == "last":
            e = b["ends"]
            few = len(self.friends()) < self.n["council"]
            return dict(base, kicker="The end of the count", title="It's going to rain", paras=[e["ask"]] + ([e["third"]] if "third" in s["flags"] else []), note="", pic=self.place(),
                        opts=[opt(e["open"]["label"]), opt(e["council"]["label"], e["council"]["need"] if few else "", off=few), opt(e["keep"]["label"])])
        if p == "end":
            return dict(base, kicker=b["title"], title=b["ends"][s["end"]]["label"], paras=self.ending(), note="", pic=self.place(), opts=[opt("And after")])
        if p == "after":
            return dict(base, kicker=b["title"], title="And after", paras=[], rows=[(self.chief(f)["id"], b["chapters"][f]["coda"][s["met"][f]["how"]]) for f in s["order"] if f in s["met"]],
                        more=b["ends"]["last"], note="", pic=None, opts=[opt("Back to the welcome")])
        raise KeyError(p)

    def do_words(self, o):
        """What an errand could pay, under its button. What goes wrong is for the roll to tell."""
        g = o.get("get", {})
        pay = "a card for your deck" if g.get("card") else ""
        t = terms_words("You", add({k: v for k, v in g.items() if k != "card"}, None if o.get("roll") else o.get("cost")), "start your next game with")
        if not o.get("roll"):
            return "No roll. " + (t or "It pays %s." % pay)
        return "Roll %d or more on a d20, and it pays: %s" % (self.need_for(o["roll"]), (pay + ("." if not t else ", and more.")) if pay else t[0].lower() + t[1:])

    def way_words(self, w):
        """What a way in does, in short, under its button."""
        bits = [terms_words("You", w.get("you", {}), "start with"), terms_words("They", w.get("rival", {}), "start with")]
        return " ".join(x for x in bits if x) + (" They won't forget it." if w.get("hard") else "")

    def ending(self):
        s, e = self.s, self.book["ends"]
        late = s["late"]
        came = len(self.friends())
        out = [e["late"] if late else e["ontime"]] + list(e[s["end"]]["text"]) + [next(c["text"] for c in e["company"] if came >= c["least"])]
        if "share" in s["flags"]:
            out.append(e["share"])
        if self.beside() and s["met"].get(s["order"][-1], {}).get("how") in ("share", "toll"):      # that table was won
            out.append(self.beside()["end"])
        if self.filled("owe"):
            out.append(self.filled("owe")["end"])
        return [x for x in out if x]

    # ---------- answering ----------
    def choose(self, i):
        """Takes option i of the page. Returns "deal" when it is time to play, "home" when the story is done, None otherwise."""
        s, b, p = self.s, self.book, self.s["page"]
        opts = self.page()["opts"]
        if not 0 <= i < len(opts) or opts[i].get("off"):
            return None
        if p == "intro":
            s["form"], s["page"] = {}, "form"
        elif p == "form":
            self.fill(i)
        elif p == "reveal":
            s["page"] = "scene"
        elif p == "scene":
            s["way"], s["page"] = i, "beside" if self.last and self.friends() and b.get("beside") else "ready"
            fl = self.chapter["ways"][i].get("flag")
            if fl and fl not in s["flags"]:
                s["flags"].append(fl)
        elif p == "beside":
            came = self.friends()
            s["beside"], s["page"] = came[i] if i < len(came) else "", "ready"
        elif p == "ready":
            return "deal"
        elif p == "won":
            self.won(i)
        elif p == "lost":
            if i == 0:
                if self.coat("again"):
                    self.use("again")
                else:
                    s["days"] -= self.n["again"]
                s["page"] = "scene"
            else:
                s["days"] -= self.n["round"]
                self.met("round")
                c = self.book["chapters"][s["order"][s["at"] - 1]]
                self.say("The long way round", [c["round"]])
        elif p == "said":
            self.on()
        elif p == "card":
            if i < len(s["offer"]):
                s["taking"], s["page"] = s["offer"][i], "swap"
            else:
                self.on()
        elif p == "swap":
            out = self.could_leave()
            if i < len(out):
                m = s["deck"]["main"]
                m[m.index(out[i][0])] = s["taking"]
                s.setdefault("gained", [])
                for won in [s["gained"]] + ([s.setdefault("fresh", [])] if s.get("own") else []):
                    if out[i][0] in won:                     # a won card that is let go again doesn't come along
                        won.remove(out[i][0])
                    won.append(s["taking"])
                s["log"].append("%s took the place of %s." % (self.cards[s["taking"]]["name"], self.cards[out[i][0]]["name"]))
                self.on()
            else:
                s["page"] = "card"
        elif p == "road":
            if i == 0:
                s["days"] -= self.n["chapter"]
                s["page"] = "reveal" if self.last else "scene"
            elif i > len(self.gap()):
                s["page"] = "join"
            else:
                k, key, _ = self.gap()[i - 1]
                s["errand"], s["page"] = [k, key], "errand"
                s["sides" if k == "side" else "jobs"].append(key)
                s["days"] -= self.n["job"]
        elif p == "learn":
            self.learn(self.could_learn()[i][0]["key"])
            self.on()
        elif p == "join":
            j = self.could_join()
            now = s["deck"].get("key") if s.get("own") else None
            if i < len(j) and j[i][1] != now:
                came = self.join(j[i][1])
                who = self.chief(j[i][0])["name"].split(",")[0]
                s["log"].append("%s's people and yours play one deck." % who)
                self.say(self.two_words(j[i][1]), [JOIN_SAY % who], self.came_words(came), s["deck"]["citadel"]["chief"])
                s["said"]["kicker"] = "On the road"
            elif i == len(j) and s.get("own"):
                came = self.part()
                s["log"].append("You went back to your own people's deck.")
                self.say(C.deck_name(s["deck"]), [PART_SAY], self.came_words(came), s["deck"]["citadel"]["chief"])
                s["said"]["kicker"] = "On the road"
            else:
                s["page"] = "road"
        elif p == "errand":
            o = self.errand()["do"][i]
            if o.get("roll"):
                s["doing"], s["page"] = i, "roll"
            else:
                words = self.gets(o.get("get"), o.get("cost"))
                self.said(o["say"], words)
        elif p == "roll":
            o = self.errand()["do"][s["doing"]]
            s["drawn"] += 1
            v = i + 1 if s["dice"] == "own" else random.Random("%s roll %s" % (s["seed"], s["drawn"])).randint(1, 20)
            ok = v >= self.need
            if not ok and self.coat("reroll"):
                s["rolled"], s["page"] = v, "again"
                return None
            self.settle(o, ok, v)
        elif p == "again":
            if i == 0:
                self.use("reroll")
                s["page"] = "roll"
            else:
                self.settle(self.errand()["do"][s["doing"]], False, s["rolled"])
        elif p == "last":
            s["end"], s["page"], s["late"] = ("open", "council", "keep")[i], "end", s["days"] < 0
        elif p == "end":
            s["page"] = "after"
        elif p == "after":
            return "home"
        return None

    def settle(self, o, ok, v):
        """What the d20 brought."""
        words = self.gets(o.get("get")) if ok else self.gets({}, o.get("cost"))
        self.said(o["win"] if ok else o["lose"], words, "You rolled %d." % v)

    @staticmethod
    def came_words(came):
        return "" if not came else "The card you won comes with you." if len(came) == 1 else "%s cards you won come with you." % number(len(came)).capitalize()

    def said(self, text, words, roll=""):
        s = self.s
        pic = self.chief(s["errand"][1])["id"] if s["errand"][0] == "side" else None
        self.say(self.errand()["title"], ([roll] if roll else []) + [text], words, pic)
        s["said"]["kicker"] = "A day on the road"

    def met(self, how):
        """This chapter is over: how it went goes on the page of the story so far, and the road goes on."""
        s = self.s
        f = self.fac
        s["met"][f] = {"how": how, "turns": s.get("turns", 0)}
        s["log"].append("%s. %s" % (self.chapter["title"], {"share": "%s came with you." % self.chief(f)["name"], "toll": "You took what you wanted and went on.", "round": "You went the long way round."}[how]))
        s["bag"] = {}
        s["todo"] = ["last"] if self.last else []
        s["at"] += 1
        s["way"] = None

    def won(self, i):
        s, c, hard, last = self.s, self.chapter, self.chapter["ways"][self.s["way"]].get("hard"), self.last
        pic = self.chief(self.fac)["id"]
        k = s["at"]
        self.met("share" if i == 0 else "toll")
        if i == 0:
            paras = ([c["sorry"]] if hard else []) + [c["share"][1]]
            if hard:
                s["days"] -= self.n["sorry"]
            words = ""
        else:
            paras, words = [c["toll"][1]], ""
            if not last:
                s["bag"] = add(s["bag"], self.n["toll"])
                words = terms_words("You", self.n["toll"], "start your next game with")
        if not last:
            s["todo"].insert(0, "card")
        self.say(c["title"], paras, words, pic)
        s["said"]["kicker"] = "%s. Chapter %d of %d" % (self.book["acts"][self.act(k)][0], k + 1, len(s["order"]))

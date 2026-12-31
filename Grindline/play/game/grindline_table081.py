#!/usr/bin/env python3
"""GRINDLINE 0.8.1: two to four people at one computer, passing the mouse (GEM-153, on the real engine).

One idea holds it together: exactly one person sits at the table at a time, and only that person is "human" to the rules.
Everybody else is called by name, the way the rivals are. So a card, a square or a window says "you" to the one who holds
the mouse, and needs to know nothing about the others.

    p.person    True for every person, always
    p.human     True only while that person sits (in a game for one: always, as before)

    sit(p)      p takes the mouse: PLAY["me"], the Heart, the shops and the story are p's own from now on
    stand()     nobody sits: the rivals play, and whatever happens to a person is kept for that person's next turn
    each(ps)    walks through ps and seats every person for as long as the loop looks at them (Monday and Sunday work)
    everyone()  news for the whole table: no "you", and the window shows once

Every person has their own Heart (dream, family, promises), shops, story scenes, skills and starting bag. The stock market, the
paper, the city events, the lots and the rivals are shared. Two or more people always use the game's dice (Michael, 12-19).
A season for one never makes a Table, so nothing here runs in it."""
from __future__ import annotations

import re
from contextlib import contextmanager

MOST = 4
COLORS = ("gold", "rose", "violet", "emerald")


def of(gp):
    return (getattr(gp, "PLAY", None) or {}).get("table")


def is_person(p):
    """A person at this computer, sitting or not. A rival is neither."""
    return bool(getattr(p, "human", False) or getattr(p, "person", False))


def clean_names(names, taken=()):
    """Everybody needs their own name on the board: a second Sam becomes Sam 2, and nobody can be called Tanner."""
    out, used = [], {str(t).split()[0].lower() for t in taken} | {"you"}
    for i, n in enumerate(names):
        n = " ".join(str(n or "").split()) or f"Player {i + 1}"
        base, k = n, 2
        first = lambda s: s.split()[0].lower()
        while first(n) in used:
            parts = base.split()
            n = " ".join([f"{parts[0]}{k}"] + parts[1:])
            k += 1
        used.add(first(n))
        out.append(n)
    return out


def you_say(line, name):
    """'Casey bumped Sam back 2 squares.' for Sam: 'Casey bumped you back 2 squares.'"""
    first = str(name).split()[0]
    line = re.sub(rf"\bSomeone tell {re.escape(first)} that\b", "Word is that", line)
    line = re.sub(rf"\b{re.escape(first)}'s\b", "your", line)
    line = re.sub(rf"\b{re.escape(first)}\b", "you", line)
    return re.sub(r"(^|[.!?] )you(r?)\b", lambda m: m.group(1) + "You" + m.group(2), line)


OWN_PLAY = ("monday_cash", "nx_human", "overtime", "instead_me")
OWN_WINDOW = ("week_open_cash", "hours", "hours_spent", "max_spendable", "hours_week", "cc_applied", "cc_rebate_note",
              "herald_lines", "herald_entries", "herald_eff", "herald_counters_owned")


class _Seated(list):
    def __init__(self, table, players):
        super().__init__(list.__iter__(players) if isinstance(players, _Seated) else players)
        self.table = table

    def __iter__(self):
        return self.table.each(self)


class Seat:
    """What belongs to one person and not to the table."""

    def __init__(self, i, who):
        self.i, self.who = i, dict(who)
        self.name, self.path = str(who.get("name") or f"Player {i + 1}"), who.get("path") or "corporate"
        self.p = self.heart = self.shop = self.story = None
        self.log, self.decklog = [], []                      # this person's year, for the last page
        self.tip = False
        self.own = {"play": {}, "window": {}}
        self.mail = []                                       # [(title, [lines])], read at the start of the next turn

    def save(self, box, keys, what):
        self.own[what] = {k: box[k] for k in keys if k in box}

    def load(self, box, keys, what):
        box.update((k, v) for k, v in self.own[what].items() if k in keys)


def belongings(gp, people, seed, diff, say, ask, auto, here, voice=None, flows=None):
    """A Heart and a set of shops for each person, on their own dice; with a welcome behind it, the bag that was packed there."""
    import copy
    import json
    import os
    import grindline_heart as gh
    import grindline_shop as gs
    import grindline_welcome072 as wf
    out = []
    with open(os.path.join(here, "grindline_shop.json"), encoding="utf-8") as f:
        shop_doc = json.load(f)
    for i, w in enumerate(people):
        w = dict(w)
        own = seed_for(seed, i)
        w["heart"] = gh.Heart(gh.load(os.path.join(here, "grindline_heart.json")), own, diff, say=say, ask=ask, auto=auto)
        w["heart"].V = voice or {}
        w["shop"] = gs.Shop(copy.deepcopy(shop_doc), own, say=say, ask=ask, auto=auto)
        flow = (flows or [None] * len(people))[i]
        if flow is not None:
            def apply(p, flow=flow, shop=w["shop"]):
                wf.apply_to_human(p, flow.wiz, deck_obj=gp.DECK, shop_obj=shop)
                wf.wrap_interview_bonus(shop, p)
            w["apply"] = apply
        out.append(w)
    return out


def seed_for(seed, i):
    """The first person has the season's own number, so their welcome deals what it always dealt."""
    return int(seed) + 1009 * i


class Table:
    def __init__(self, gp, people, rivals=True, state=None, on_turn=None):
        """people: [{"name", "path", "person": {skills...}, "heart": Heart, "shop": Shop, "apply": fn(p)}]"""
        self.gp = gp
        names = clean_names([w.get("name") for w in people], [r["name"] for r in gp.PLAY.get("rival_docs") or []])
        self.seats = [Seat(i, dict(w, name=n)) for i, (w, n) in enumerate(zip(people, names))]
        for s in self.seats:
            s.heart, s.shop = s.who.get("heart"), s.who.get("shop")
        self.rivals_on, self.state, self.on_turn = bool(rivals), state, on_turn          # state: what the window knows, when there is one
        self.now, self.all, self.week = None, False, 0

    # ------------------------------------------------------------------ who is here
    def seat(self, p):
        return next((s for s in self.seats if s.p is p), None)

    def people(self):
        return [s.p for s in self.seats if s.p is not None]

    def rivals(self, docs):
        """The rivals who fill the empty chairs."""
        return list(docs)[:max(0, MOST - len(self.seats))] if self.rivals_on else []

    # ------------------------------------------------------------------ sitting down and standing up
    def sit(self, p):
        if p is self.now:
            return self.seat(p)
        self._keep()
        s, gp = self.seat(p), self.gp
        for q in self.people():
            q.human = q is p
        self.now = p
        gp.PLAY["me"], gp.PLAY["path"], gp.PLAY["person"] = p, s.path, s.who.get("person") or {}
        gp.PLAY["player_name"] = s.name
        gp.PLAY["log"] = s.log
        gp.HEART, gp.SHOP = s.heart, s.shop
        if getattr(gp, "DECK", None) is not None:
            gp.DECK.log = s.decklog
        if getattr(gp, "DESK", None) is not None:
            gp.DESK.shop = s.shop
        r17 = getattr(gp, "R17", None)
        if r17 is not None and s.story is not None:
            r17.parts["story"] = s.story
        s.load(gp.PLAY, OWN_PLAY, "play")
        if self.state is not None:
            s.load(self.state, OWN_WINDOW, "window")
            self.state.update(player_display_name=s.name, cc_token=s.who.get("token"), cc_character=s.who.get("character"), cc_flow=s.who.get("flow"))
        return s

    def _keep(self):
        """What the last one had on the table goes back to their chair before somebody else sits down."""
        s = self.seat(self.now) if self.now is not None else None
        if s is not None:
            s.save(self.gp.PLAY, OWN_PLAY, "play")
            if self.state is not None:
                s.save(self.state, OWN_WINDOW, "window")

    def stand(self):
        self._keep()
        dk = getattr(self.gp, "DECK", None)
        if self.now is not None and dk is not None and dk.peek_pending:          # the tip belongs to the one who bought it
            self.seat(self.now).tip, dk.peek_pending = True, False
        for q in self.people():
            q.human = False
        self.now = None

    def _back(self, was):
        self.sit(was) if was is not None else self.stand()

    def each(self, players):
        """The players, one after the other, each person seated while the loop looks at them."""
        was = self.now
        try:
            for p in (list(list.__iter__(players)) if isinstance(players, list) else list(players)):
                if getattr(p, "person", False):
                    self.sit(p)
                elif self.now is not None:
                    self.stand()
                yield p
        finally:
            self._back(was)

    def seated(self, players):
        """The same list, but a loop over it seats each person. A part may walk through it as often as it likes."""
        return _Seated(self, players)

    @contextmanager
    def everyone(self):
        was, self.all = self.now, True
        self.stand()
        try:
            yield self
        finally:
            self.all = False
            self._back(was)

    # ------------------------------------------------------------------ news for somebody who isn't sitting
    def away(self, p):
        return bool(getattr(p, "person", False) and not p.human)

    def post(self, p, title, lines):
        s = self.seat(p)
        if s is not None and not self.gp.PLAY.get("auto"):
            s.mail.append((str(title), [str(x) for x in lines]))

    def _aim_hook(self):
        """A card aimed at somebody who isn't sitting: a reaction card answers by itself, and the news waits for them."""
        dk = getattr(self.gp, "DECK", None)
        if dk is None or getattr(dk, "_table081", None) is self:
            return
        aim = dk._aim
        dk._table081 = self

        def _aim(src, t, card, depth=0):
            n = len(dk.ticker)
            r = aim(src, t, card, depth)
            if depth == 0 and self.away(t):
                self.post(t, f"{src.name.split()[0]} played {card.get('name', 'a card')} on you", self.news(dk.ticker[n:], t, str(card.get("text") or "")))
            return r
        dk._aim = _aim

    @staticmethod
    def news(lines, t, text=""):
        """What the paper would say, told to the one it happened to. Hand play: "Casey just wrote ... Sloane played it on Casey" under a title that had said so."""
        me, out = re.escape(t.name.split()[0]), []
        for x in lines:
            if str(x).startswith("Roz Tuttle:"):
                continue
            x = re.sub(rf"^\S+ played [^.]+ on {me}\.\s*", "", str(x))
            x = re.sub(rf"^\({me}: (.+?)\)$", r"You get \1", x) if re.match(rf"^\({me}: \+", x) else re.sub(rf"^\({me}: (.+?)\)$", r"You: \1", x)
            x = re.sub(rf"\b{me} lost: ", "You lost: ", x)
            if x.strip():
                out.append(x.strip())
        return out or [text]

    # ------------------------------------------------------------------ the season
    def make(self, state, tmpl, data):
        """The people take their chairs. state(cfg, data) makes a player."""
        gp, out = self.gp, []
        for s in self.seats:
            gp.PLAY["path"] = s.path
            cfg = dict(tmpl, name=s.name, path=s.path, person=True)
            s.p = state(cfg, data)
            s.p.person, s.p.human, s.p.seat081 = True, False, s.i
            out.append(s.p)
        return out

    def start(self, players, ctx, shop_ctx):
        """The dream, the family and the names, for each person."""
        gp = self.gp
        for p in self.each(players):
            if not getattr(p, "person", False):
                continue
            if gp.HEART:
                p.partner, p.kids = True, 1
                self._family_names(gp.HEART)
                gp.HEART.ctx = dict(ctx)
                gp.HEART.intake(p)
            if gp.SHOP:
                gp.SHOP.ctx, gp.SHOP.me = dict(shop_ctx), p
        self._aim_hook()

    def _family_names(self, heart):
        """Nobody comes home to somebody called like the player in the next chair."""
        here = {s.name.split()[0].lower() for s in self.seats}
        spare = [n for n in ("Jo", "Alex", "Kit", "Noor", "Lee") if n.lower() not in here]
        for cid, nm in list(heart.names.items()):
            if str(nm).split()[0].lower() in here and spare:
                heart.names[cid] = spare.pop(0) + str(nm)[len(str(nm).split()[0]):]

    def bags(self, players):
        """After the decks are dealt: the first job, the two cards and the one thing each person brought."""
        for p in self.each(players):
            s = self.seat(p)
            if s is not None and s.who.get("apply"):
                s.who["apply"](p)

    def stories(self, players, prices):
        """After R17's own start: everybody has their own scenes to live through."""
        r17 = getattr(self.gp, "R17", None)
        one = r17.get("story") if r17 is not None else None
        if one is None:
            return
        import grindline_story0718
        for i, s in enumerate(self.seats):
            s.story = one if i == 0 else grindline_story0718.build(r17)
            if i:
                s.story.rng.seed(r17.seed * 6007 + 618 + 1009 * i)
        for p in self.each(players):
            if getattr(p, "person", False) and self.seat(p).i > 0 and self.seat(p).story is not None:
                self.seat(p).story.start_season(players, prices)

    def turn(self, p, week, data, ctx):
        """The mouse goes to p. Then Monday as p sees it: the paper, the scene, the family, the news that waited."""
        gp, s = self.gp, self.seat(p)
        self.week = int(week)
        self.stand()
        if not gp.PLAY.get("auto"):
            self.pass_mouse(s, week)
        self.sit(p)
        self.turn_of = p
        if self.on_turn is not None:
            self.on_turn(s, week, data)
        gp.PLAY["monday_cash"] = (week, float(p.cash))
        mail, s.mail = s.mail, []
        if mail:
            gp.tell(p, "Since your last turn", [f"{t}: {' '.join(ls)}" if len(mail) > 1 else " ".join([t + "."] + ls) for t, ls in mail[-6:]],
                    menu_id="notice_r2", own_lines=True)
        if gp.HEART:
            gp.HEART.week_open(week, p, dict(ctx))
        if gp.SHOP:
            gp.SHOP.week_open(week, p)
        if s.story is not None:
            s.story.week_open(week, ctx["players"])
        if gp.climb_on() is not None:
            gp.climb_on().turn(p)

    turn_of = None

    def headed(self, menu):
        """On Sunday and early Monday the windows come one after the other. Each one opens with the name of whose it is."""
        if not isinstance(menu, dict) or self.now is None or self.all or self.now is self.turn_of or menu.get("id") == "pass_mouse":
            return menu
        first, t = self.seat(self.now).name.split()[0], str(menu.get("title") or "")
        if t and not t.startswith(first):
            menu = dict(menu, title=f"{first}: {t}")
        return menu

    def pass_mouse(self, s, week):
        gp = self.gp
        gp.set_menu({"id": "pass_mouse", "title": f"Pass the mouse to {s.name}", "input_mode": "buttons", "subtitle": f"It is {s.name}'s turn, week {week}.",
                     "table": self.card(s, week),
                     "options": [{"key": "", "label": "I'm ready", "button_label": "I'm ready", "cost": "", "effect": "", "disabled": False, "disabled_reason": None}]})
        try:
            gp.ask(f" === Pass the mouse to {s.name} (week {week}). Enter when you're ready: ")
        except EOFError:
            pass
        finally:
            gp.set_menu(None)

    # ------------------------------------------------------------------ Monday and Sunday work that is one person's own
    def deck_monday(self, week, players):
        dk = self.gp.DECK
        plain, n = dk.players, len(dk.ticker)
        dk.players = self.seated(players)
        try:
            dk.week_open(week)
        finally:
            dk.players = plain

    def peeks(self, players, rng, data, prices, week, roll):
        """The two hot tips, told to the one who paid for them."""
        gp = self.gp
        for p in self.each(self.people()):
            if gp.DECK and self.seat(p).tip:
                self.seat(p).tip = False
                gp.DECK.do_peek(rng, data, prices, week, roll)
            if gp.SHOP and gp.SHOP.peek_pending:
                gp.SHOP.do_peek(rng, data, prices, week, roll)

    def sunday(self, week, players, close):
        """The table looks at the week together: everybody's own page, by name."""
        gp = self.gp
        for p in self.each(self.people()):
            if getattr(p, "burnout_lost", False):
                continue
            if gp.HEART:
                gp.HEART.week_close(week, p)
            close()

    def heard(self, p, ev):
        """Something was written down for a person who isn't sitting. A bump or a rent must not pass them by."""
        if p is None or self.all or not self.away(p):
            return
        k, cap = ev.get("kind"), str(ev.get("caption") or "")
        title = "Your piece was moved" if ev.get("type") == "move" and k == "bump" else \
            "Rent for you" if ev.get("type") == "property" and k == "rent" and ev.get("side") == "in" else None
        if title and cap:
            self.post(p, title, [self.heard_words(ev, k) or you_say(cap, p.name)])

    def heard_words(self, ev, k):
        """Hand play, week 24: "You bumped you back 4 squares." The caption spoke to the one who did it, so say it from the facts."""
        try:
            if k == "bump":
                n = int(ev["n"])
                return f"{str(ev['by']).split()[0]} bumped you back {n} square{'' if n == 1 else 's'} to {ev['space']}."
            lots = self.gp.PROPERTY
            lot = next(x for x in (lots.lots.values() if isinstance(lots.lots, dict) else lots.lots) if x["id"] == ev["lot"])
            return f"{str(ev['payer']).split()[0]} paid you ${int(ev['amount']):,} at {lots.lot_name(lot)}."
        except (KeyError, TypeError, ValueError, AttributeError, StopIteration):
            return ""

    def card(self, s, week):
        """What the window needs for the page between two turns. Nothing from anybody's hand."""
        return {"name": s.name, "i": s.i, "color": COLORS[s.i % 4], "week": int(week), "of": len(self.seats),
                "job": getattr(s.p, "role_title", ""), "next": [q.name for q in self.seats]}

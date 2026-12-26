#!/usr/bin/env python3
"""GRINDLINE 0.8.0: the welcome, from the train to Monday morning (GEM-694 item 5).

One object holds every pick: how hard, whose dice, a face and a name, a career and its first job, six skill points, two feats, two cards and
one thing, a dream. The window shows it as nine painted pages (Dexter's, Shakespeare's words); the text game asks the same things in plain lines.
Nothing here touches the season. The whole answer is one short JSON line, so a save keeps it and plays it back.

    w = Welcome(flow, data, seed, ...)      flow is grindline_welcome072.WelcomeFlow, which still deals the cards and keeps the state
    w.paint(hover) -> (picture, hits)       w.click(token) -> None, "back" or "done"      w.type(key)       letters for the name
    w.answer() -> str                       Welcome.take(flow, answer) -> dict            puts an answer into the flow"""
from __future__ import annotations

import json
import os
import re
import random

import grindline_char_creation as gcc
import grindline_skills080 as SK
import grindline_welcome072 as WF

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = ("hello", "dice", "you", "work", "skills", "feats", "bag", "dream", "ready")
NAME_LONG = 24


def deal_dreams(seed, here=None):
    """The two dreams the season itself deals (grindline_heart.intake draws them first, from the same dice)."""
    import grindline_heart as gh
    doc = gh.load(os.path.join(here or HERE, "grindline_heart.json"))
    return random.Random((seed or 0) * 7919 + 17).sample(doc["ambitions"], 2)


class Welcome:
    def __init__(self, flow, data, seed, people=1, family=False, dice="own", difficulty="thick", table="", here=None, skills_on=True, can_switch=True, nth=0, taken=()):
        self.flow, self.wiz, self.data, self.seed, self.here = flow, flow.wiz, data, int(seed), here or HERE
        self.doc = SK.load(self.here)
        self.people, self.family, self.table, self.can_switch = int(people), bool(family), table, can_switch
        self.nth, self.taken = int(nth), set(taken)               # the second person at the table (0.8.1): no question that is settled already
        self.page, self.tab, self.sel = "you" if self.nth else "hello", "work", None
        self.typed = False
        st = self.wiz.state
        self.p = {"difficulty": "story" if family else difficulty, "dice": "game" if self.people >= 2 else dice, "name": st["player_name"],
                  "character": st.get("character_id") or (self.wiz.characters()[0]["id"] if self.wiz.characters() else ""), "path": st["path"],
                  "job": self.wiz.offers_for_path(st["path"])[0]["id"], "ranks": {}, "feats": [], "cards": [], "gear": "", "dream": "", "skills_on": bool(skills_on)}
        if self.p["character"] in self.taken:
            self.p["character"] = next((c["id"] for c in self.wiz.characters() if c["id"] not in self.taken), self.p["character"])
        self.dreams = deal_dreams(self.seed, self.here)
        self._words = self._pics = None

    def recall(self, p):
        """The same person again, a season later: everything they chose before, but the cards and the dream are dealt fresh."""
        p = dict(p or {})
        for k in ("name", "path", "skills_on", "gear"):
            if k in p:
                self.p[k] = p[k]
        self.p["ranks"], self.p["feats"] = dict(p.get("ranks") or {}), list(p.get("feats") or [])
        jobs = [o["id"] for o in self.wiz.offers_for_path(self.p["path"])]
        self.p["job"] = p.get("job") if p.get("job") in jobs else jobs[0]
        if p.get("character") in [c["id"] for c in self.wiz.characters()] and p.get("character") not in self.taken:
            self.p["character"] = p["character"]
        if not self.family and p.get("difficulty"):
            self.p["difficulty"] = p["difficulty"]
        self.page = next((q for q in self.order() if not self.done(q)), "ready")

    def set_family(self, on):
        self.family = bool(on)
        if on:
            self.p["difficulty"] = "story"

    # ------------------------------------------------------------------ words and pictures
    @property
    def w(self):
        if self._words is None:
            import grindline_welcome080_screens as S
            self._words = S.words(self.here)
        return self._words

    def pics(self):
        """Every painting the nine pages show, once. A painting that isn't installed is left out and its place stays plain."""
        if self._pics is None:
            import grindline_bigprint as B
            f = lambda kind, name: B.find(kind, name, [self.here])
            P = {"*": f("loading", "loading_01_morning_commute")}
            P.update({c["id"]: f("standee", os.path.splitext(str(c.get("file", "")))[0]) for c in self.wiz.characters()})
            P.update({k: f("card", f"p_{k}_1") for k in gcc.PATH_ORDER})
            import grindline_fullart080 as F
            def cat(c):                                         # 0.8.3: a good card with no painting yet shows its drawn cat, as it does in your hand
                try:
                    return F.cat_picture(c, size=(600, 340))
                except Exception as exc:
                    print("[welcome] cat:", repr(exc))
            P.update({c["id"]: f("card", c["id"]) or cat(c) for c in self.wiz.dealt_rares})
            P.update({g["id"]: f("start", g["id"]) for g in self.gear()})
            P.update({a["id"]: f("card", a["id"]) or cat(dict(id=a["id"], name=a["name"], type="milestone")) for a in self.dreams})
            self._pics = P
        return self._pics

    def careers(self):
        ps = self.data["paths"]
        return [dict(id=k, name=ps[k]["name"], first=ps[k]["titles"][0], last=self.w["work_page"]["last"].get(k, ps[k]["titles"][-1]), pay=ps[k]["shift_pay"][0], hours=ps[k]["shift_hours"][0])
                for k in gcc.PATH_ORDER]

    def jobs(self, k=None):
        p = self.data["paths"][k or self.p["path"]]
        say = self.w["work_page"]["jobs"]                         # Shakespeare: "$130 a shift" and "$15 more" under it read as $145
        fx = lambda o: say[o["id"][-1]].format(n=abs(int(o.get("tier1_shift_pay_delta", 0) or 0))) if o["id"][-1] in say else o["effect_line"]
        return [dict(id=o["id"], title=o["title"], employer=o["employer"], effect=fx(o), pay=p["shift_pay"][0] + int(o.get("tier1_shift_pay_delta", 0) or 0),
                     hours=max(3, p["shift_hours"][0] + int(o.get("tier1_shift_hours_delta", 0) or 0))) for o in self.wiz.offers_for_path(k or self.p["path"])]

    def cards(self):
        import grindline_bigprint as B
        try:                                                    # 0.8.3: the jackpots print the prize they pay (Gandor's numbers go on when the season starts)
            with open(os.path.join(self.here, "grindline_rulings0717.json"), encoding="utf-8") as fh:
                j = json.load(fh)["measured"]["jackpots"]
            now = {k: v["text"] for k, v in j["cards"].items()} if j.get("on") else {}
        except (OSError, ValueError, KeyError):
            now = {}
        def text(c):
            if c["id"] in now:
                return B.clean(now[c["id"]])
            full = int(c.get("cash") or 0)
            if full <= 0:
                return B.clean(c["text"])
            t = re.sub(r"(, )?\+\$%s( and )?" % f"{full:,}", "", c["text"])          # the sum is told once, for every act (Shakespeare)
            half, most = gcc.scale_starting_rare_cash(full, 1, 24), gcc.scale_starting_rare_cash(full, 7, 24)
            return B.clean(t + " " + self.w["bag"]["cash_card"].format(now=f"{half:,}", three_quarters=f"{most:,}", full=f"{full:,}"))
        return [dict(id=c["id"], name=c["name"], hours=int(c.get("hours", 0)), text=text(c)) for c in self.wiz.dealt_rares]

    def gear(self):
        return [dict(id=g["id"], name=g["name"], text=g["effect_line"]) for g in self.wiz.cc_data["starter_gear"] if g["id"] in WF.LIVE_GEAR]

    def grey(self, picked=None, tab=None):
        got = self.p["feats"] if picked is None else picked
        m = SK.SkillsFeatsManager(data=self.doc)
        return {k: v for k, v in m.grey_for(self.p["ranks"], got, self.family).items() if k not in got}

    # ------------------------------------------------------------------ the pages
    def order(self):
        return [q for q in PAGES if (self.p["skills_on"] or q not in ("skills", "feats")) and not (self.nth and q in ("hello", "dice"))]

    def paint(self, hover=None):
        import grindline_skills_screens as K
        import grindline_welcome080_screens as S
        p, w = self.p, self.w
        if self.page == "hello":
            facts = {k: t for k, _, t in WF.DIFFICULTIES}
            return S.paint_hello(w, dict(pick=p["difficulty"], facts=facts, pics=self.pics(), locked="story" if self.family else None, skills_on=p["skills_on"]), hover)
        if self.page == "dice":
            return S.paint_dice(w, dict(pick=p["dice"], locked="With two or more of you, the game rolls for everybody." if self.people >= 2 else None), hover)
        if self.page == "you":
            ch = [dict(id=c["id"], label=c.get("label", ""), bio=c.get("bio", ""), rgb=tuple(c.get("base_rgb") or (240, 230, 206)), taken=c["id"] in self.taken) for c in self.wiz.characters()]
            return S.paint_you(w, dict(chars=ch, pick=p["character"], name=p["name"] + ("|" if self.typed and len(p["name"]) < NAME_LONG else ""), pics=self.pics()), hover)
        if self.page == "work":
            return S.paint_work(w, dict(careers=self.careers(), pick=p["path"], jobs=self.jobs(), job=p["job"], pics=self.pics(), skills_on=p["skills_on"]), hover)
        if self.page == "skills":
            return K.paint_skills(self.doc, dict(ranks=p["ranks"], sel=self.sel, career_short=K.SHORT.get(p["path"], "my job"), step=(5, 9)), hover)
        if self.page == "feats":
            return K.paint_feats(self.doc, dict(tab=self.tab, picked=p["feats"], need=2, step=(6, 9), go=w["next"]["6"], grey=self.grey()), hover)
        if self.page == "bag":
            return S.paint_bag(w, dict(cards=self.cards(), cards_picked=p["cards"], gear=self.gear(), gear_pick=p["gear"], pics=self.pics()), hover)
        if self.page == "dream":
            ds = [dict(id=a["id"], name=a["name"], text=a["pitch"], steps=[m["name"] for m in a["milestones"]]) for a in self.dreams]
            return S.paint_dream(w, dict(dreams=ds, pick=p["dream"], pics=self.pics()), hover)
        return S.paint_ready(w, self.ready(), hover)

    def dream_short(self):
        """'run the Crosstown Marathon': Shakespeare's short form, by the dream's own order in the file."""
        import grindline_heart as gh
        short = [q.strip() for q in self.w["ready"]["dream_note"].split(": ", 1)[1].rstrip(".").split(",")]
        ids = [a["id"] for a in gh.load(os.path.join(self.here, "grindline_heart.json"))["ambitions"]]
        i = ids.index(self.p["dream"]) if self.p["dream"] in ids else 0
        return short[i] if i < len(short) else next(a["name"] for a in self.dreams if a["id"] == self.p["dream"])

    def ready(self):
        p = self.p
        car = next(c for c in self.careers() if c["id"] == p["path"])
        job = next(j for j in self.jobs() if j["id"] == p["job"])
        best = max(p["ranks"], key=p["ranks"].get) if p["ranks"] else ""
        nm = {x["id"]: x["name"] for x in self.doc["skills"] + self.doc["feats"]}
        cards, gear = {c["id"]: c for c in self.cards()}, {g["id"]: g for g in self.gear()}
        ch = next((c for c in self.wiz.characters() if c["id"] == p["character"]), {"id": ""})
        t = [self.w["difficulty"][p["difficulty"]][0], "Your own dice" if p["dice"] == "own" else "The game's dice"] + ([self.table] if self.table else [])
        return dict(name=p["name"], career=car["name"], skill=nm.get(best, ""), feat=nm.get((p["feats"] + [""])[0], ""), feat2=nm.get((p["feats"] + ["", ""])[1], ""),
                    dream=self.dream_short(), job=f"{job['title']} at {job['employer']}", char=dict(id=ch["id"], rgb=tuple(ch.get("base_rgb") or (240, 230, 206))),
                    bag=[(cards[c]["name"], c) for c in p["cards"]] + [(gear[p["gear"]]["name"], p["gear"])], table=t, skills_on=p["skills_on"], pics=self.pics())

    def done(self, q):
        """Is this page answered? The green button asks the same."""
        p = self.p
        return {"you": bool(p["name"].strip()), "work": bool(p["job"]), "skills": sum(p["ranks"].values()) == self.doc["rules"]["skill_points"],
                "feats": len(p["feats"]) == self.doc["rules"]["starting_feats"], "bag": len(p["cards"]) == 2 and bool(p["gear"]), "dream": bool(p["dream"])}.get(q, True)

    # ------------------------------------------------------------------ what a press does
    def click(self, tok):
        p, od = self.p, self.order()
        kind, _, i = str(tok).partition(":")
        if tok == "":
            n = od.index(self.page)
            if n == 0:
                return "back"
            self.page, self.typed = od[n - 1], False
            return None
        if tok == "next":
            if not self.done(self.page):
                return None
            if self.page == "ready":
                late = next((q for q in od if not self.done(q)), None)      # a change of career can leave a page open
                if late is None:
                    return "done"
                self.page = late
                return None
            self.page, self.typed = od[od.index(self.page) + 1], False
            if self.page == "skills" and self.sel is None:
                self.sel = self.doc["skills"][0]["id"]
            return None
        if tok == "redo":
            p.update(ranks={}, feats=[], cards=[], gear="", dream="")
            self.page = "you"
            return None
        if kind == "page":
            self.page = {"1": "you" if self.nth else "hello", "4": "work", "7": "bag"}.get(i, "you" if self.nth else "hello")
            return None
        if tok == "skills_switch":
            if self.can_switch:
                p["skills_on"] = not p["skills_on"]
            return None
        getattr(self, "_c_" + self.page)(kind, i, tok)
        return None

    def _c_hello(self, kind, i, tok):
        if kind == "pick" and i in ("story", "thick", "master") and not (self.family and i != "story"):
            self.p["difficulty"] = i

    def _c_dice(self, kind, i, tok):
        if kind == "pick" and i in ("own", "game") and not (self.people >= 2 and i == "own"):
            self.p["dice"] = i

    def _c_you(self, kind, i, tok):
        if kind == "pick" and i not in self.taken:
            self.p["character"] = i
        elif tok == "roll":
            self.p["name"], self.typed = self.flow.name_rng.choice(gcc.CROSSTOWN_NAMES), False

    def _c_work(self, kind, i, tok):
        if kind == "pick" and i != self.p["path"]:
            self.p["path"], self.p["job"] = i, self.jobs(i)[0]["id"]
        elif kind == "job":
            self.p["job"] = i

    def _c_skills(self, kind, i, tok):
        r, R = self.p["ranks"], self.doc["rules"]
        if kind in ("look", "more", "less"):
            self.sel = i
        if kind == "more" and sum(r.values()) < R["skill_points"] and r.get(i, 0) < R["max_skill_rank"]:
            r[i] = r.get(i, 0) + 1
        elif kind == "less" and r.get(i, 0) > 0:
            r[i] -= 1
            if not r[i]:
                del r[i]
        elif tok == "suggest":
            self.p["ranks"] = dict(self.doc["starter_packs"][self.p["path"]])
            self.sel = max(self.p["ranks"], key=self.p["ranks"].get)
        elif tok == "clear":
            r.clear()

    def _c_feats(self, kind, i, tok):
        f = self.p["feats"]
        if kind == "tab":
            self.tab = i
        elif kind == "feat":
            if i in f:
                f.remove(i)
            elif len(f) < self.doc["rules"]["starting_feats"]:
                f.append(i)

    def _c_bag(self, kind, i, tok):
        c = self.p["cards"]
        if kind == "card":
            if i in c:
                c.remove(i)
            elif len(c) < 2:
                c.append(i)
        elif kind == "gear":
            self.p["gear"] = i

    def _c_dream(self, kind, i, tok):
        if kind == "pick":
            self.p["dream"] = i

    def _c_ready(self, kind, i, tok):
        pass

    def type(self, key):
        """A key on the name page. The first letter starts a new name. True when it was used."""
        if self.page != "you":
            return False
        n = self.p["name"]
        if key == "backspace":
            self.p["name"], self.typed = (n[:-1] if self.typed else ""), True
        elif key == "space":
            if self.typed and n and len(n) < NAME_LONG:
                self.p["name"] = n + " "
        elif len(key) == 1 and (key.isalnum() or key in "'-."):
            n = n if self.typed else ""
            self.p["name"], self.typed = (n + key)[:NAME_LONG], True
        else:
            return False
        return True

    # ------------------------------------------------------------------ the answer
    def answer(self):
        p = dict(self.p, name=" ".join(self.p["name"].split())[:NAME_LONG] or "You")
        if not p["skills_on"]:
            p["ranks"], p["feats"] = {}, []
        return json.dumps(p, separators=(",", ":"), ensure_ascii=False)

    @staticmethod
    def take(flow, answer):
        """An answer (from the window, or from a save) into the flow. Anything that doesn't fit falls back to a plain choice."""
        try:
            p = json.loads(answer) if isinstance(answer, str) else dict(answer or {})
        except ValueError:
            p = {}
        z, st = flow.wiz, flow.wiz.state
        doc = SK.load()
        if p.get("difficulty") in ("story", "thick", "master"):
            flow.difficulty = st["difficulty"] = p["difficulty"]
        st["player_name"] = str(p.get("name") or st["player_name"])[:NAME_LONG]
        if p.get("character") in [c["id"] for c in z.characters()]:
            st["character_id"] = p["character"]
        if p.get("path") in gcc.PATH_ORDER:
            st["path"] = p["path"]
        ids = [o["id"] for o in z.offers_for_path(st["path"])]
        st["job_offer_id"] = p.get("job") if p.get("job") in ids else (ids or [None])[0]
        dealt = [c["id"] for c in z.dealt_rares]
        st["rare_ids"] = ([c for c in p.get("cards") or [] if c in dealt] + [c for c in dealt if c not in (p.get("cards") or [])])[:2]
        st["starter_gear_id"] = p.get("gear") if p.get("gear") in WF.LIVE_GEAR else "sg_travel_mug"
        st["season_mode"] = flow.mode_id or "standard_36"
        on = p.get("skills_on", True) is not False
        sk = {s["id"] for s in doc["skills"]}
        ranks = {k: int(v) for k, v in (p.get("ranks") or {}).items() if k in sk and 0 < int(v) <= doc["rules"]["max_skill_rank"]}
        if sum(ranks.values()) > doc["rules"]["skill_points"]:
            ranks = {}
        ft = {f["id"] for f in doc["feats"]}
        feats = [f for f in dict.fromkeys(p.get("feats") or []) if f in ft][:doc["rules"]["starting_feats"]]
        return {"skills_on": on, "skills": (ranks or dict(doc["starter_packs"][st["path"]])) if on else {},
                "feats": (feats or list(SK.BOT_FEATS[:2])) if on else [], "dream": p.get("dream") or "", "dice": "own" if p.get("dice") == "own" else "system"}


def plain_questions(ask, say, path, family=False, here=None):
    """The text game: six points and two feats in plain lines. Returns {"skills_on", "skills", "feats"}."""
    doc = SK.load(here)
    pack = doc["starter_packs"][path]
    nm = {s["id"]: s["name"] for s in doc["skills"]}
    say(""); say(f" {doc['titles']['skills_page'].upper()}  {doc['titles']['skills_sub']}")
    for n, s in enumerate(doc["skills"], 1):
        say(f"   {n:>2}. {s['name']}: {s['ranks'][0]}")
    say("   Suggested for your job: " + ", ".join(f"{nm[k]} {v}" for k, v in pack.items()) + ".")
    ranks = {}
    for _ in range(20):
        a = str(ask(" Type the numbers, one for each point, like 1 1 1 4 4 9. Enter takes the suggestion, off plays without skills and feats: ") or "").strip().lower()
        if a in ("off", "no"):
            return {"skills_on": False, "skills": {}, "feats": []}
        if not a:
            ranks = dict(pack)
            break
        got = [int(x) for x in a.replace(",", " ").split() if x.isdigit() and 1 <= int(x) <= len(doc["skills"])]
        ranks = {doc["skills"][n - 1]["id"]: got.count(n) for n in dict.fromkeys(got)}
        if len(got) == doc["rules"]["skill_points"] and max(ranks.values()) <= doc["rules"]["max_skill_rank"]:
            break
        say(f"   That is {len(got)} of 6 points" + (", and three is the most in one skill." if got and max(ranks.values()) > 3 else "."))
        ranks = dict(pack)
    say(""); say(f" {doc['titles']['feats_page'].upper()}  {doc['titles']['feats_sub']}")
    for n, f in enumerate(doc["feats"], 1):
        say(f"   {n:>2}. {f['name']}: {f['text']}")
    feats = list(SK.BOT_FEATS[:2])
    for _ in range(20):
        a = str(ask(" Two numbers, like 3 9. Enter takes Early Bird and Firm Handshake: ") or "").strip()
        if not a:
            break
        got = list(dict.fromkeys(int(x) for x in a.replace(",", " ").split() if x.isdigit() and 1 <= int(x) <= len(doc["feats"])))
        if len(got) == 2:
            feats = [doc["feats"][n - 1]["id"] for n in got]
            break
        say("   Two different numbers, please.")
    return {"skills_on": True, "skills": ranks, "feats": feats}

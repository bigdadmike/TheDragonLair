#!/usr/bin/env python3
"""GRINDLINE 0.7.18: "Six O'Clock", the main story (nine scenes and a small one) and its six side stories.

Words: Shakespeare and Quill (grindline_story_main.json, grindline_story_side.json, both used as delivered).
Numbers: Gandor (GRL_0.7.18_counted-together_GAN_v1.md).
- A scene keeps its week. A Heart choice on the same week moves to the next free week of its act; if there is none,
  both play, the Heart's first.
- Every scene is one window with the choices, then one with what came of it. What you chose is a flag in HEART.flags.
- From scene 2 every rival has one hour more a week, whatever you chose, until the vote (unless the vote goes to Dawnwick).
- "Everybody's Hour" needs three districts: a finished Weekend Project wins its home district.
Only seasons started with the 0.7.18 rules have it. It needs the Heart layer: no Heart, no story."""
from __future__ import annotations

import random

import grindline_rules0717 as R

MAIN, SIDE, DOORS = "grindline_story_main.json", "grindline_story_side.json", "grindline_story_feats.json"      # DOORS: 0.8.0, nine choices that need a feat
VOTE, LAST = "ms_08_the_vote", "ms_09_six_oclock"
ENDS = ("ms_end_long", "ms_end_six", "ms_end_every")
DISTRICTS_FOR_EVERY = 3


def build(rules):
    if not R.at_least(rules.edition, "0.7.18"):
        return None
    main, side = R.load_json(MAIN, rules.here), R.load_json(SIDE, rules.here)
    if R.at_least(rules.edition, "0.8.0"):
        add_doors(main, R.load_json(DOORS, rules.here))
    return Story(rules, main, side)


def add_doors(main, doors):
    """0.8.0 (Shakespeare; numbers signed by Gandor): nine scenes get one more choice, last in the list, for a player with one feat."""
    by = {s["id"]: s for s in main["scenes"]}
    for sid, o in doors["scenes"].items():
        o = dict(o, effects=dict(o["effects"]))
        fl = o["effects"].get("flag")
        if isinstance(fl, list):
            o["effects"]["flag"], o["effects"]["flags"] = fl[0], fl[1:]
        by[sid]["options"].append(o)
    for x in doors["extra_lines"]:
        by[x["scene"]].setdefault("text_if", []).insert(0, {"flag": x["text_if"], "text": x["text"]})


def merged(eff, more):
    """Two effects dicts as one: numbers add up, closeness adds up by person, a second flag is kept beside the first."""
    out = dict(eff or {})
    for k, v in (more or {}).items():
        if k == "closeness":
            c = dict(out.get(k) or {})
            for who, n in v.items():
                c[who] = c.get(who, 0) + n
            out[k] = c
        elif k == "flag":
            out["flags"] = list(out.get("flags") or []) + [v]
        elif isinstance(v, (int, float)) and isinstance(out.get(k), (int, float)):
            out[k] = out[k] + v
        else:
            out[k] = v
    return out


class Story:
    def __init__(self, rules, main, side):
        self.r, self.gp, self.data, self.main, self.side = rules, rules.gp, rules.data, main, side
        self.mode = ((self.data.get("meta") or {}).get("mode_id")) or "standard_36"
        self.key = "standard_36" if self.mode == "endless" else self.mode
        self.rng = random.Random(rules.seed * 6007 + 618)
        self.plan, self.done, self.rival_hour, self.week = {}, [], False, 0
        self.scenes = {s["id"]: s for s in main["scenes"] + side["scenes"]}
        for s in main["scenes"] + side["scenes"]:                  # the main story first where two land together
            w = (s.get("weeks") or {}).get(self.key)
            if w:
                self.plan.setdefault(int(w), []).append(s["id"])

    @property
    def heart(self):
        return getattr(self.gp, "HEART", None)

    # ---------------------------------------------------------------- the season
    def start_season(self, players, prices):
        h = self.heart
        if h is None:
            return
        import grindline_heart as gh
        for w in sorted(self.plan):
            for dl in list(h.dilemmas.get(w) or []):
                lo, hi = gh.ACT_WEEKS[gh.act_of(w)]
                free = [x for x in list(range(w + 1, hi + 1)) + list(range(lo + 1, w)) if not h.dilemmas.get(x) and x not in self.plan]
                if free:
                    h.dilemmas[w].remove(dl)
                    h.dilemmas.setdefault(free[0], []).append(dl)

    def week_open(self, week, players):
        self.week = int(week)
        h = self.heart
        if h is None or h.me is None:
            return
        self._districts()
        for sid in list(self.plan.get(self.week) or []):
            self._play(self.scenes[sid])
        if any(s == "ms_02_two_more_hours" for s in self.plan.get(self.week + 1) or []):
            self._paper(self.week + 1, self.main["rivals"]["herald_scene_2"])       # printed in the paper of that Monday

    def hours(self, p):
        """The rivals signed as well: one hour a week each, whatever you chose."""
        return 1 if self.rival_hour and not getattr(p, "human", False) else 0

    # ---------------------------------------------------------------- flags
    def has(self, f):
        return f in self.heart.flags

    def won_districts(self):
        pr = self.r.get("projects_") or self.r.get("projects")
        me = self.heart.me
        try:
            return sorted({str(pr._proj(pid)["home_district"]) for pid in pr.done(me)}) if pr is not None else []
        except Exception:
            return []

    def _districts(self):
        if not self.has("ms_three_districts") and len(self.won_districts()) >= DISTRICTS_FOR_EVERY:
            self.heart.flag("ms_three_districts")

    def _line(self, node, key):
        """A text, or the one its first matching flag asks for."""
        for alt in node.get(key + "_if") or []:
            if self.has(alt["flag"]):
                return alt["text"]
        return node.get(key) or ""

    # ---------------------------------------------------------------- one scene
    def _effects(self, o):
        eff = dict(o.get("effects") or {})
        for x in o.get("effects_if") or []:
            if self.has(x["flag"]):
                eff = merged(eff, x["effects"])
        return eff

    def _words(self, o, eff):
        """What the button says it does, in whole words."""
        h, bits = self.heart, []
        if o.get("button_says"):
            bits.append(o["button_says"])
            eff = {k: v for k, v in eff.items() if k not in ("hours_weekly", "weeks")}
        n = eff.get("hours_weekly")
        if n:
            bits.append(f"{n:+d} hour{'' if abs(n) == 1 else 's'} a week")
        if eff.get("burnout", 0) < 0:
            bits.append(f"clears {-eff['burnout']} Burnout")
        rest = {k: v for k, v in eff.items() if k not in ("hours_weekly", "weeks", "closeness", "flag", "flags") and not (k == "burnout" and v < 0)}
        if rest:
            bits.append(self.gp._dilemma_effect_summary(rest))
        for cid, v in (eff.get("closeness") or {}).items():
            bits.append(f"{h.nm(cid).split(' (')[0]} {v:+d}")
        ks = self.r.get("keepsakes")
        if ks is not None and h is not None and h.me is not None:
            import grindline_rulings0717 as _RL
            if ks.has_overflow(h.me, eff, _RL.on()):
                return ks.rewrite_effect_text(", ".join(bits))
        return ", ".join(bits)

    def _play(self, s):
        if s["id"] in self.done:
            return
        if s.get("only_if_any") and not any(self.has(f) for f in s["only_if_any"]):
            return
        h, gp = self.heart, self.gp
        self.done.append(s["id"])
        sk = self.r.get("skills")
        opts = [o for o in s["options"] if (not o.get("only_if") or self.has(o["only_if"]))
                and (not o.get("only_if_feat") or (sk is not None and sk.has(h.me, o["only_if_feat"])))]
        effs = [self._effects(o) for o in opts]
        text = h._names_in(self._line(s, "text"))
        if gp.PLAY.get("auto") or not gp.PLAY.get("on"):
            i = self.rng.randrange(len(opts))
        else:
            h.say(""); h.say(f" STORY   {s['name']}"); h.say(f"   {text}")
            rows = []
            for n, (o, e) in enumerate(zip(opts, effs), 1):
                lbl, does = h._names_in(o["label"]), self._words(o, e)
                h.say(f"   {n}. {lbl}" + (f" ({does})" if does else ""))
                rows.append({"key": str(n), "label": lbl, "cost": "", "effect": does, "button_label": f"{lbl} · {does}" if does else lbl,
                             "disabled": False, "disabled_reason": None})
                if o.get("only_if_feat"):                          # why this choice is here: the feat's name on its button
                    rows[-1]["feat"] = sk.ft[o["only_if_feat"]]["name"]
                    rows[-1]["effect"] = f"{rows[-1]['feat']}. {does}"
                    rows[-1]["button_label"] = f"{lbl} · {rows[-1]['effect']}"
            gp.set_menu({"id": "heart_dilemma", "dilemma_id": s["id"], "story": True, "title": s["name"], "subtitle": text,
                         "input_mode": "buttons", "options": rows})
            try:
                while True:
                    a = str(h.ask(" Which? ") or "").strip()
                    if a.isdigit() and 1 <= int(a) <= len(opts):
                        i = int(a) - 1
                        break
                    h.say(" Type the number of a choice.")
            finally:
                gp.set_menu(None)
        o, eff = opts[i], effs[i]
        clear = -min(0, eff.get("burnout", 0))
        if gp.RL.on() is not None:
            gp.RL.on().take_over()                                 # the window after a scene speaks of this scene only
        h.apply({k: v for k, v in eff.items() if k != "flags" and not (k == "burnout" and v < 0)}, why=s["id"], story_choice=True, title=h._names_in(s["name"]))
        for f in eff.get("flags") or []:
            h.flag(f)
        self._clear_burnout(h.me, clear)
        after = h._names_in(self._line(o, "after"))
        if hasattr(gp, "record_event"):
            gp.record_event(h.me, {"type": "event", "kind": "dilemma", "dilemma_id": s["id"], "name": s["name"], "choice": h._names_in(o["label"]),
                                   "caption": f"{s['name']}: {h._names_in(o['label'])}."})
        gp.tell(h.me, s["name"], [after], menu_id="notice_r2", button="Go On", over=True)
        h.life.append((self.week, f"{s['name']}: {o['label'][:1].lower() + o['label'][1:]}."))
        for nxt in self.scenes.values():                           # "one week after": the night clerk, once Page Nine has played
            wa = nxt.get("weeks_after")
            if wa and wa["scene"] == s["id"]:
                self.plan.setdefault(self.week + int(wa["weeks"]), []).append(nxt["id"])
        self._turns(s["id"])

    def _clear_burnout(self, p, n):
        for pile in (p.hand, p.discard, p.deck):
            for c in [c for c in pile if c.get("id") == "burnout"][:n]:
                pile.remove(c)
                n -= 1

    def _turns(self, sid):
        """What a scene changes besides its choice."""
        h = self.heart
        if sid == "ms_02_two_more_hours":
            self.rival_hour = True
        elif sid == VOTE:
            end = self.ending_id()
            if end in ("ms_end_six", "ms_end_every"):
                self.rival_hour = False
                self._paper(self.week + 1, self.main["rivals"]["herald_after_vote"][end])
        elif sid == LAST:                                          # Gandor's page: the last scene takes back what is still signed for
            e = self.main["endings"].get(self.ending_id()) or {}
            if self.has("ms_signed") and not self.has("ms_gave_back") and e.get("effects_if_still_signed"):
                h.apply(e["effects_if_still_signed"], why=sid)

    def _paper(self, week, text):
        news = getattr(self.gp, "NEWS", None)
        if news is not None and hasattr(news, "queue_brief"):
            news.queue_brief(week, text, good=True, kind="story")

    # ---------------------------------------------------------------- the last page
    def ending_id(self):
        h = self.heart
        return next((f for f in ENDS if h is not None and f in h.flags), None)

    def last_page(self):
        """[the ending's line, one side story's line]: at most two, and none for a story that never got that far."""
        h, out = self.heart, []
        if h is None:
            return out
        e = self.main["endings"].get(self.ending_id())
        if e:
            out.append(h._names_in(self._line(e, "last_page")))
        side = {x["flag"]: x["text"] for s in self.side["scenes"] for x in s.get("last_page") or []}
        late = next((f for f in reversed(h.flags) if f in side), None)
        if late:
            out.append(h._names_in(side[late]))
        return out

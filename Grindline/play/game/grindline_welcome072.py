#!/usr/bin/env python3
"""GRINDLINE 0.7.2 welcome flow (0.7.13.2: Master blurb, Field Guide, P1_GEM-296 18 town tickets / +$25 rollover)."""
from __future__ import annotations

import copy
import random

import grindline_char_creation as gcc

DIFFICULTIES = (
    ("story", "Story-Heavy", "A gentle start: $400 extra, easier interviews, softer rivals, and more room before Burnout sends you to the Clinic."),
    ("thick", "In the Thick of It", "The normal game. Rent is due, rivals are hungry, and every hour counts."),
    ("master", "Master", "A lean start: $100 less, food costs $10 more a week, sharper rivals, and less room before the Clinic."),
)

LIVE_GEAR = {
    "sg_travel_mug": "Applied: +1 hour every week (stacks with Transport gear).",
    "sg_thrift_blazer": "Applied: +1 to promotion interviews, +1 starting Clout.",
    "sg_used_tablet": "Applied: -15% tuition; +1 Credential on your first Study each week.",
    "sg_transit_card": "Applied: +$15 back every week; once per Act, move your commute 1 square more or less.",
    "sg_earbuds": "Applied: +1 Joy every Sunday; your first overtime Burnout card never arrives.",
    "sg_pocket_ledger": "Applied: one free Exchange visit per Act; your shares pay you 10% more.",
    "sg_folding_umbrella": "Applied: cancels the first bad Weather or Transit headline each Act.",
    "sg_tiffin_lunchbox": "Applied: +$15 back every week on food; no Hangry cards in Act 1.",
}
GEAR_LATER_REASON = "Arrives in a later build"
ROLL_TOKEN = "__ROLL__"


def _season_choices():
    try:
        import grindline_modes as _gm
        return tuple((m["id"], f"{m['label']} ({m.get('short', '')})", m.get("blurb", ""), False, None) for m in _gm.modes())
    except Exception:
        return (("classic_24", "Classic Short Season (24 weeks)", "", False, None),)


SEASON_CHOICES = _season_choices()

FIELD_GUIDE_LINES = (
    "Your week: you have 28 regular hours. Every card costs some. You can go up to 8 hours over; each card that runs into overtime adds a Burnout card to your deck, at most 2 a week (1 at the Family Table). A ride and the Travel Flask give you more regular hours, up to 35.",
    "Four meters decide the season: Bankroll, Clout, Credentials and Joy. There are five ways to win; Goals [T] shows the one you are closest to. A win only counts near the end, so hold on to it.",
    "The Career Desk [J] is where you apply for a promotion (4 hours, and you see your chance first). It also has an Extra Shift, a Night Study and other ways to use spare hours.",
    "The Market [K] has a tile for everything you can buy or start: Shop, Insurance, Stocks, Property, Career, the Weekly Draw and Projects. Property [P] opens once you have gone round the board once.",
    "Stocks [X]: 8 companies and 4 funds. Prices move every Monday. Your 401k saves a small part of your pay each Sunday, and your boss adds the same.",
    "Weekend Projects [O]: from week 3, pick one and work on it once a week for 3 weeks. You get a keepsake card that is yours for the season. Now and then a rival offers you a favor, too.",
    "Six travelers walk the board: the Postman, the Clown, the Tax Collector, the Bandit, the Ice Cream Man and the Newspaper Boy. Things that stop the Bandit or halve the tax are sold in the shops you land on, not in the Market.",
    "Every Monday opens with the Weekly Draw and the Crosstown Herald, whose headline changes a rule for the week. Press F1 for Help, C for the Card Library, and F5 to save. Continue on the title screen brings you back.",
)


def _opt(key, label, effect="", disabled=False, reason=None, **extra):
    o = {"key": str(key), "label": label, "cost": "", "effect": effect,
         "button_label": label + (f" · {effect}" if effect else ""),
         "disabled": bool(disabled), "disabled_reason": reason}
    o.update(extra)
    return o


def _old_season(v):
    """The words before the colon stand on the button; the rest comes when you press it."""
    return f"This season was begun in {v or 'an older version'} and stays there. Start a new one here."      # Oracle, 12-22 20:25


def _when(t):
    """2026-12-28 16:05 -> Dec 28, 4:05 PM"""
    import time
    try:
        x = time.strptime(str(t), "%Y-%m-%d %H:%M")
        return f"{time.strftime('%b', x)} {x.tm_mday}, {x.tm_hour % 12 or 12}:{x.tm_min:02d} {'AM' if x.tm_hour < 12 else 'PM'}"
    except ValueError:
        return str(t)


def load_menu(saves, room=False):
    """0.9.1: Load a Game, or (room) which of three running games makes room for a new one."""
    import re
    opts = []
    for s in saves:
        bits = [b.strip() for b in str(s["doc"].get("label") or "").split("\u00b7")]
        who, rest = bits[0] or "A saved game", [b for b in bits[1:] if b]
        rest = [re.sub(r"\bWk (\d+)", r"Week \1", re.sub(r"\bWk (\d+)/(\d+)", r"Week \1 of \2", b)) for b in rest]
        week = ", ".join(b for b in rest if b.lower().startswith(("week", "year")))
        line = ", ".join(([week] if week else []) + [b for b in rest if not b.lower().startswith(("week", "year"))] + ([f"saved {_when(s['doc'].get('saved_at'))}"] if s["doc"].get("saved_at") else []))
        over = bool((s["doc"].get("extra") or {}).get("done"))
        opts.append(_opt(s["name"], who + (" (finished)" if over else ""), line, disabled=not room and not s["ok"], reason=None if s["ok"] else _old_season(s.get("from"))))
    if room:
        return {"id": "title_room", "title": "Three games are waiting", "input_mode": "buttons", "options": opts + [dict(_opt("back", "Back"), category="leave")],
                "subtitle": "There is room for three. Which one should make room for the new game? It is kept in the saves folder, but it leaves this list."}
    return {"id": "title_load", "title": "Load a Game", "subtitle": "Every game has its own place. Which one do you want to go on with?", "input_mode": "buttons",
            "options": opts + [dict(_opt("back", "Back"), category="leave")]}


def title_menu(save_info=None, saves=None):
    if save_info and save_info.get("over"):                # 0.9.1: the last page was read, so the green button is a new game
        cont = _opt("continue", "Continue", disabled=True, reason="Your last season is over: Load a Game opens it again.")
    elif save_info and save_info.get("ok"):
        cont = _opt("continue", f"Continue · {save_info.get('label', 'saved game')}")
    elif save_info:
        cont = _opt("continue", "Continue", disabled=True, reason=_old_season(save_info.get("from")))
    else:
        cont = _opt("continue", "Continue", disabled=True, reason="No saved game yet: F5 saves during play")
    return {
        "id": "title_screen", "title": "GRINDLINE",
        "subtitle": "Climb the ladder, trade the market, and keep a life worth coming home to.",
        "input_mode": "buttons",
        "options": [_opt("new", "Start New Game"), cont] + ([_opt("load", "Load a Game")] if saves else []) + [_opt("guide", "Field Guide"), _opt("library", "Card Library"), _opt("help", "Help"), _opt("quit", "Quit to Desktop")],
    }


def field_guide_menu():
    return {"id": "field_guide", "title": "Field Guide", "subtitle": " ".join(FIELD_GUIDE_LINES),
            "input_mode": "buttons", "options": [_opt("back", "Back to the Title Screen")]}


def welcome_difficulty_menu(default="thick"):
    opts = [_opt(key, label + (" (Default)" if key == default else ""), blurb) for key, label, blurb in DIFFICULTIES]
    return {"id": "welcome_difficulty", "title": "Welcome to Crosstown",
            "subtitle": "Glad you're here. Crosstown runs on rent, rumors and a season of short weeks. First, how would you like to play?",
            "input_mode": "buttons", "options": opts}


def name_menu(default_name):
    return {"id": "cc_name", "title": "Step 1 of 6 · Your Name",
            "subtitle": f"Type the name Crosstown will know you by and press Enter, or roll one. Current pick: {default_name}",
            "input_mode": "text", "options": [_opt(ROLL_TOKEN, "Roll a Crosstown Name")]}


class WelcomeFlow:
    STEP_TITLES = {
        1: "Step 2 of 6 · Career Path",
        2: "Step 3 of 6 · First Job Offer",
        3: "Step 4 of 6 · Starting Rares",
        4: "Step 5 of 6 · Starter Gear",
        5: "Step 6 of 6 · Board Token",
    }

    mode_id = None
    expansions = ()

    def mode_label(self):
        try:
            import grindline_modes as _gm
            m = _gm.get(self.mode_id or _gm.default_id())
            out = f"{m['label']} ({m.get('short', '')})" if m else "Standard Season"
        except Exception:
            out = "Standard Season"
        if self.expansions:
            try:
                import grindline_expansions as _gx
                out += " + " + ", ".join(_gx.labels(self.expansions))
            except Exception:
                pass
        return out

    def __init__(self, game_data, deck_data, cc_data=None, seed=1, default_path="corporate", default_diff="thick"):
        self.wiz = gcc.CharacterCreationWizard(game_data, deck_data, cc_data=cc_data, seed=seed,
                                               default_path=default_path, default_diff=default_diff)
        self.name_rng = random.Random(int(seed) * 59 + 3)
        self.wiz.state["player_name"] = self.name_rng.choice(gcc.CROSSTOWN_NAMES)
        self.difficulty = self.wiz.state["difficulty"]

    def step_menu(self, step):
        m = copy.deepcopy(self.wiz.build_step_menu(step))
        m["title"] = self.STEP_TITLES.get(step, m.get("title", ""))
        if step == 3:
            need = 2 - len(self.wiz.state["rare_ids"])
            m["title"] = f"Step 4 of 6 · Pick {need} Starting Rare" + ("s" if need != 1 else "")
            m["subtitle"] = "A season has four acts. Pick two rare cards to start with. The ones that pay cash pay half in Act 1, three-quarters in Act 2, and all of it after that."
        if step == 4:
            for o in m["options"]:
                gid = o.get("gear_id")
                if gid not in LIVE_GEAR:
                    o["disabled"] = True
                    o["disabled_reason"] = "coming in a later build"
                    o["button_label"] = o.get("label", gid)
                else:                              # 0.7.16: the button says what the item does; labels wrap now
                    eff = str(o.get("effect", "") or "")
                    o["button_label"] = f"{o.get('label', gid)}  ·  {eff}" if eff else o.get("label", gid)
                    o["detail"] = eff
        if step == 5 and m.get("id") == "cc_step_character":
            m["title"] = "Step 6 of 6 · Who You Are"
            m["subtitle"] = "Pick the character who walks the board for you. The look never changes the numbers."
        elif step == 5:
            m["subtitle"] = "Your token rides above your piece on the board. The look never changes the numbers."
            for o in m["options"]:
                eff = str(o.get("effect", "") or "")
                o["button_label"] = f"{o.get('label', '')}  ·  {eff}" if eff else o.get("label", "")
                o["detail"] = eff
        if step in (1, 2, 3):
            for o in m["options"]:
                o.setdefault("detail", o.get("effect", ""))
        m["options"].append(_opt("", "Back"))
        return m

    def season_menu(self):
        opts = [_opt(str(i), label, blurb, disabled=dis, reason=rsn, mode=mode)
                for i, (mode, label, blurb, dis, rsn) in enumerate(SEASON_CHOICES, 1)]
        opts.append(_opt("", "Back"))
        return {"id": "cc_season", "title": "Step 7 of 7 · Season Length",
                "subtitle": "How long is this run?", "input_mode": "buttons", "options": opts}

    def receipt_menu(self):
        st = self.wiz.state
        off = self.wiz.selected_offer()
        gear = self.wiz.selected_gear()
        tok = self.wiz.selected_token()
        rares = [c["name"] for c in self.wiz.dealt_rares if c["id"] in st["rare_ids"]]
        who = f"Character: {self.wiz.selected_character().get('label', '')}." if self.wiz.characters() else f"Token: {tok.get('name', '')}."
        diff_lbl = {k: lbl for k, lbl, _ in DIFFICULTIES}.get(self.difficulty, "In the Thick of It")
        path_nm = ((self.wiz.game_data.get("paths") or {}).get(st["path"]) or {}).get("name", st["path"].title())
        # 0.7.16 r2: three short lines, so the last fact ("Game: ...") is no longer cut off.
        sub = (f"{st['player_name']}, {off.get('title', 'Intern')} at {off.get('employer', 'Crosstown')}.\n"
               f"Rares: {', '.join(rares)}. Gear: {gear.get('name', '')}.\n"
               f"{who} Difficulty: {diff_lbl}. Game: {self.mode_label()}.")
        return {"id": "cc_receipt", "title": "Ready to Clock In?", "subtitle": sub, "input_mode": "buttons",
                "options": [_opt("go", "Clock In"), _opt("redo", "Start Character Over")]}

    picked_save = None               # the game picked on Load a Game
    room = None                      # the place a new game takes from another one

    def run_title(self, ask, save_info=None, saves=None):
        while True:
            a = str(ask(title_menu(save_info, saves)) or "new").strip().lower()
            if a == "load":
                b = str(ask(load_menu(saves or [])) or "back").strip().lower()
                self.picked_save = next((s for s in saves or [] if s["name"] == b and s["ok"]), None)
                if self.picked_save:
                    return "load"
                continue
            if a == "new" and saves:
                full = [s for s in saves if s["name"].startswith("game")]
                if len(full) >= 3 and not any((s["doc"].get("extra") or {}).get("done") for s in full):
                    b = str(ask(load_menu(full, room=True)) or "back").strip().lower()
                    if b not in [s["name"] for s in full]:
                        continue
                    self.room = b
            if a == "guide":
                ask(field_guide_menu())
                continue
            if a in ("library", "help"):
                ask({"id": "field_guide", "title": "Card Library and Help",
                     "subtitle": "The Card Library (C or F2) and Help (F1 or ?) open in the 3D game. In the text game, the Field Guide has the rules.",
                     "input_mode": "buttons", "options": [_opt("back", "Back to the Title Screen")]})
                continue
            if a == "quit":
                return "quit"
            if a == "continue" and save_info and save_info.get("ok"):
                return "continue"
            return "new"

    def run_difficulty(self, ask):
        a = str(ask(welcome_difficulty_menu(self.difficulty)) or "").strip().lower()
        if a in ("story", "thick", "master"):
            self.difficulty = a
        self.wiz.state["difficulty"] = self.difficulty
        return self.difficulty

    def run_character(self, ask):
        step = 0
        while True:
            if step == 0:
                while True:
                    a = str(ask(name_menu(self.wiz.state["player_name"])) or "").strip()
                    if a == ROLL_TOKEN:
                        self.wiz.state["player_name"] = self.name_rng.choice(gcc.CROSSTOWN_NAMES)
                        continue
                    if a:
                        self.wiz.state["player_name"] = a[:24]
                    break
                step = 1
                continue
            if 1 <= step <= 5:
                a = str(ask(self.step_menu(step)) or "").strip()
                if a == "":
                    if step == 3 and self.wiz.state["rare_ids"]:
                        self.wiz.state["rare_ids"].pop()
                        continue
                    if step == 4 and self.wiz.state["rare_ids"]:
                        self.wiz.state["rare_ids"].pop()      # back to "Pick 1", never a third rare
                    step -= 1
                    continue
                nxt = self.wiz.apply_step_answer(step, a)
                if step == 4 and self.wiz.state["starter_gear_id"] not in LIVE_GEAR:
                    self.wiz.state["starter_gear_id"] = "sg_travel_mug"
                step = nxt
                continue
            if step == 6:
                self.wiz.state["season_mode"] = self.mode_id or "standard_36"
                step = 7
                continue
            a = str(ask(self.receipt_menu()) or "go").strip().lower()
            if a == "redo":
                self.wiz.state["rare_ids"] = []
                step = 0
                continue
            return dict(self.wiz.state)


def apply_to_human(me, wiz, deck_obj=None, shop_obj=None):
    off = wiz.selected_offer() or {}
    gear = wiz.selected_gear() or {}
    applied = []
    if off.get("signing_cash"):
        me.cash = float(me.cash) + float(off["signing_cash"])
        applied.append(f"+${int(off['signing_cash'])} signing cash")
    if off.get("starting_cred"):
        me.credentials = min(100, int(me.credentials) + int(off["starting_cred"]))
        applied.append(f"+{int(off['starting_cred'])} Credentials")
    st_add = int(off.get("starting_standing_delta", 0) or 0)
    if gear.get("id") == "sg_thrift_blazer":
        st_add += int(gear.get("starting_standing_delta", 1) or 1)
    if st_add:
        me.standing = min(30, int(me.standing) + st_add)
        applied.append(f"+{st_add} Standing")
    pay_d = int(off.get("tier1_shift_pay_delta", 0) or 0)
    hrs_d = int(off.get("tier1_shift_hours_delta", 0) or 0)
    if pay_d or hrs_d:
        me.path = copy.deepcopy(me.path)
        if pay_d:
            me.path["shift_pay"][0] = max(0, int(me.path["shift_pay"][0]) + pay_d)
        if hrs_d:
            me.path["shift_hours"][0] = max(3, int(me.path["shift_hours"][0]) + hrs_d)
        applied.append(f"Tier-1 shifts {pay_d:+d}$" + (f" {hrs_d:+d}h" if hrs_d else ""))
    for c in wiz.dealt_rares:
        if c["id"] in wiz.state["rare_ids"]:
            rc = deck_obj.norm(copy.deepcopy(c)) if (deck_obj is not None and hasattr(deck_obj, "norm")) else copy.deepcopy(c)
            rc["cc_rare"] = True
            if rc.get("cash"):
                rc["cc_rare_base_cash"] = int(rc["cash"])
                rc["cash"] = gcc.scale_starting_rare_cash(rc["cc_rare_base_cash"], 1)
                _rare_words16(rc)
            me.deck.append(rc)
            applied.append(f"Rare: {c['name']}")
    gid = gear.get("id")
    if gid in LIVE_GEAR:
        me.starter_gear_item = dict(gear)
        applied.append(f"Gear: {gear.get('name', gid)}")
    me.cc_bonus_hours = 1 if gid == "sg_travel_mug" else 0
    if deck_obj is not None and me.cc_bonus_hours and not getattr(deck_obj, "_cc_hours_wrapped", False):
        _orig_hm = deck_obj.hours_mod
        def _hm(p, _orig=_orig_hm):
            return _orig(p) + int(getattr(p, "cc_bonus_hours", 0) or 0)            # only a person has any
        deck_obj.hours_mod = _hm
        deck_obj._cc_hours_wrapped = True
    me.cc_state = dict(wiz.state)
    me.cc_interview_bonus = (1 if gid == "sg_thrift_blazer" else 0)
    me.cc_t2_interview_bonus = int(off.get("tier2_interview_bonus", 0) or 0)
    me.cc_weekly_rebate = 15 if gid in ("sg_transit_card", "sg_tiffin_lunchbox") else 0
    return applied


def _season_weeks():
    try:
        import sys as _sys
        gm = _sys.modules.get("grindline_modes")
        mode = (gm.ACTIVE.get("mode") if gm else None) or {}
        return int(mode.get("weeks") or mode.get("year_len") or 24)
    except Exception:
        return 24


def _rare_words16(c):
    """0.7.16 r2 follow-up: the card said +$600 while it paid +$300 (half in Act 1). Its words now follow its pay."""
    c.setdefault("cc_rare_base_text", c.get("text"))
    if c.get("cc_rare_base_text"):
        c["text"] = str(c["cc_rare_base_text"]).replace(f"+${int(c['cc_rare_base_cash']):,}", f"+${int(c['cash']):,}", 1)


def rescale_starting_rares(me, week):
    for pile in (getattr(me, "deck", []), getattr(me, "discard", []), getattr(me, "hand", [])):
        for c in pile:
            if isinstance(c, dict) and c.get("cc_rare") and c.get("cc_rare_base_cash"):
                c["cash"] = gcc.scale_starting_rare_cash(c["cc_rare_base_cash"], week, _season_weeks())
                _rare_words16(c)


def wrap_interview_bonus(shop_obj, me):
    if shop_obj is None or getattr(shop_obj, "_cc_wrapped", False):
        return
    orig = shop_obj.interview_bonus
    def _ib(p):
        b = orig(p)
        b += int(getattr(p, "cc_interview_bonus", 0) or 0)                              # only a person has any
        if int(getattr(p, "tier", 1)) == 1:
            b += int(getattr(p, "cc_t2_interview_bonus", 0) or 0)
        return b
    shop_obj.interview_bonus = _ib
    shop_obj._cc_wrapped = True

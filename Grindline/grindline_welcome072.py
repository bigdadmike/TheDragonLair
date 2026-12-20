#!/usr/bin/env python3
"""GRINDLINE 0.7.2 welcome flow: title screen, friendly welcome with difficulty, and character creation.

Pure Python (no Ursina), so it can be unit-tested. The 3D client hands in an `ask(menu) -> answer` function
that shows a structured menu and returns the clicked option's key (or typed text for a text menu).

Order (owner rule for every Simulacrum game):
  1. Title screen (Start New Game / Field Guide / Quit)
  2. Friendly welcome + difficulty (story-heavy / in the thick of it / master)
  3. How many players at this computer?  (existing 0.7.1 hot-seat step, run by grindline3d)
  4. Dice: the game rolls, or roll my own   (existing 0.7.1 step, run by grindline3d)
  5. Character creation for your seat: name, career path, first job offer, 2 starting rares,
     starter gear, board token, season length, then a receipt with "Clock In".

Bypassed by --bot, --shot*, --no-setup and --dice (SKIP_SETUP), so every automated test stays byte-identical.
"""
from __future__ import annotations

import copy
import random

import grindline_char_creation as gcc

DIFFICULTIES = (
    ("story", "Story-Heavy", "Gentle start with a $400 cushion. Take your time and enjoy Crosstown's stories."),
    ("thick", "In the Thick of It", "The standard grind. Rent is due, rivals are hungry, and every hour counts."),
    ("master", "Master", "A lean start ($150 less) and sharper rivals. For players who know the board."),
)

# Starter gear whose rules the 0.7.2 engine applies. The others stay visible but dimmed until the engine supports them.
LIVE_GEAR = {     # 0.7.4: all eight are wired (grindline_gear074.py adds the hooks the 0.7.2 engine lacked)
    "sg_travel_mug": "Applied: +1 hour every week.",
    "sg_thrift_blazer": "Applied: +1 to promotion interviews, +1 starting Standing.",
    "sg_used_tablet": "Applied: -15% tuition; +1 Credential on your first Study each week.",
    "sg_transit_card": "Applied: +$15 back every week; once per Act, move your commute 1 square more or less.",
    "sg_earbuds": "Applied: +1 Joy every Sunday; your first overtime Burnout card never arrives.",
    "sg_pocket_ledger": "Applied: one free Exchange visit per Act; +10% CTSE dividends.",
    "sg_folding_umbrella": "Applied: cancels the first bad Weather or Transit headline each Act.",
    "sg_tiffin_lunchbox": "Applied: +$15 back every week on food; no Hangry cards in Act 1.",
}
GEAR_LATER_REASON = "Arrives in a later build"
ROLL_TOKEN = "__ROLL__"

def _season_choices():
    """0.7.4: the season lengths come from grindline_modes.json (all playable on the 3D table)."""
    try:
        import grindline_modes as _gm
        return tuple((m["id"], f"{m['label']} ({m.get('short', '')})", m.get("blurb", ""), False, None) for m in _gm.modes())
    except Exception:
        return (("classic_24", "Classic Short Season (24 weeks)", "", False, None),)


SEASON_CHOICES = _season_choices()

FIELD_GUIDE_LINES = (
    "You have 40 hours a week (plus up to 8 overtime). Play cards to work, study, rest and network.",
    "Four meters decide the season: Bankroll, Clout, Credentials and Joy. Max all four, or reach a special win.",
    "Each Monday The Crosstown Herald changes the rules a little. Shops sell counters for the bad news.",
    "Promotions need Clout and Credentials, then an interview roll. Overtime adds Burnout cards.",
)


def _opt(key, label, effect="", disabled=False, reason=None, **extra):
    o = {"key": str(key), "label": label, "cost": "", "effect": effect,
         "button_label": label + (f"  ·  {effect}" if effect else ""),
         "disabled": bool(disabled), "disabled_reason": reason}
    o.update(extra)
    return o


def title_menu(save_info=None):
    if save_info and save_info.get("ok"):
        cont = _opt("continue", f"Continue · {save_info.get('label', 'saved game')}")
    elif save_info:
        cont = _opt("continue", "Continue", disabled=True, reason="Your save is from an older build")
    else:
        cont = _opt("continue", "Continue", disabled=True, reason="No saved game yet: F5 saves during play")
    return {
        "id": "title_screen",
        "title": "GRINDLINE",
        "subtitle": "Climb the ladder, trade the market, and keep a life worth coming home to.",
        "input_mode": "buttons",
        "options": [
            _opt("new", "Start New Game"),
            cont,
            _opt("guide", "Field Guide"),
            _opt("library", "Card Library"),
            _opt("help", "Help"),
            _opt("quit", "Quit to Desktop"),
        ],
    }


def field_guide_menu():
    return {
        "id": "field_guide",
        "title": "Field Guide",
        "subtitle": "  ".join(FIELD_GUIDE_LINES),
        "input_mode": "buttons",
        "options": [_opt("back", "Back to the Title Screen")],
    }


def welcome_difficulty_menu(default="thick"):
    opts = []
    for key, label, blurb in DIFFICULTIES:
        opts.append(_opt(key, label + (" (Default)" if key == default else ""), blurb))
    return {
        "id": "welcome_difficulty",
        "title": "Welcome to Crosstown",
        "subtitle": ("Glad you're here. Crosstown runs on rent, rumors and a season of short weeks. "
                     "First, how would you like to play?"),
        "input_mode": "buttons",
        "options": opts,
    }


def name_menu(default_name):
    return {
        "id": "cc_name",
        "title": "Step 1 of 6 · Your Name",
        "subtitle": f"Type the name Crosstown will know you by and press Enter, or roll one. Current pick: {default_name}",
        "input_mode": "text",
        "options": [_opt(ROLL_TOKEN, "Roll a Crosstown Name")],
    }


class WelcomeFlow:
    """Runs the welcome + character creation menus through `ask` and returns the choices."""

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

    # ---- menus -------------------------------------------------------------------------------------
    def step_menu(self, step):
        m = copy.deepcopy(self.wiz.build_step_menu(step))
        m["title"] = self.STEP_TITLES.get(step, m.get("title", ""))
        if step == 3:
            need = 2 - len(self.wiz.state["rare_ids"])
            m["title"] = f"Step 4 of 6 · Pick {need} Starting Rare" + ("s" if need != 1 else "")
            m["subtitle"] = ("Two rares join your Week-1 deck. Cash rares pay half in Act 1, three-quarters in Act 2, "
                             "and full from Act 3.")
        if step == 4:
            for o in m["options"]:
                gid = o.get("gear_id")
                if gid not in LIVE_GEAR:
                    o["disabled"] = True
                    o["disabled_reason"] = "coming in a later build"
                    o["button_label"] = o.get("label", gid)
                else:
                    o["button_label"] = o.get("label", gid)
                o["detail"] = o.get("effect", "")
        if step == 5 and m.get("id") == "cc_step_character":
            m["title"] = "Step 6 of 6 · Who You Are"         # 0.7.10: a standee, not a token
            m["subtitle"] = "Pick the character who walks the board for you. The look never changes the numbers."
        elif step == 5:
            m["subtitle"] = "Your token rides above your piece on the board. The look never changes the numbers."
            for o in m["options"]:
                o["button_label"] = o.get("label", "")
                o["detail"] = o.get("effect", "")
        if step in (1, 2, 3):
            for o in m["options"]:
                o.setdefault("detail", o.get("effect", ""))
        # Back button (key "") on steps after the first choice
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
        diff_lbl = {k: lbl for k, lbl, _ in DIFFICULTIES}.get(self.difficulty, "In the Thick of It")
        path_nm = ((self.wiz.game_data.get("paths") or {}).get(st["path"]) or {}).get("name", st["path"].title())
        sub = (f"{st['player_name']}, {off.get('title', 'Intern')} at {off.get('employer', 'Crosstown')} ({path_nm}).  "
               f"Rares: {', '.join(rares)}.  Gear: {gear.get('name', '')}.  Token: {tok.get('name', '')}.  "
               f"Difficulty: {diff_lbl}.  Game: {self.mode_label()}.")
        return {"id": "cc_receipt", "title": "Ready to Clock In?", "subtitle": sub, "input_mode": "buttons",
                "options": [_opt("go", "Clock In"), _opt("redo", "Start Character Over")]}

    # ---- runner ------------------------------------------------------------------------------------
    def run_title(self, ask, save_info=None):
        """Returns 'new', 'continue' or 'quit'."""
        while True:
            a = str(ask(title_menu(save_info)) or "new").strip().lower()
            if a == "guide":
                ask(field_guide_menu())
                continue
            if a in ("library", "help"):
                # 0.7.10.1: in 3D these open over the title screen and never reach here; the text game says where
                ask({"id": "field_guide", "title": "Card Library and Help",
                     "subtitle": "The Card Library (C or F2) and Help (F1 or ?) open in the 3D game. "
                                 "In the text game, the Field Guide has the rules.",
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
        """Seven steps with Back. Returns the wizard state dict."""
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
                    step -= 1
                    continue
                nxt = self.wiz.apply_step_answer(step, a)
                if step == 4 and self.wiz.state["starter_gear_id"] not in LIVE_GEAR:
                    self.wiz.state["starter_gear_id"] = "sg_travel_mug"
                step = nxt
                continue
            if step == 6:
                # 0.7.4: the season length is chosen on the title screen (grindline_modes.json), so no step 7
                self.wiz.state["season_mode"] = self.mode_id or "standard_36"
                step = 7
                continue
            a = str(ask(self.receipt_menu()) or "go").strip().lower()
            if a == "redo":
                self.wiz.state["rare_ids"] = []
                step = 0
                continue
            return dict(self.wiz.state)


# ---- applying the choices to the engine's human seat ------------------------------------------------
def apply_to_human(me, wiz, deck_obj=None, shop_obj=None):
    """Apply job offer, starting rares and starter gear to the human RivalState. Touches no RNG."""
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
    # Tier-1 shift pay / hours live on the seat's own copy of its path, so they end at Tier 2 by themselves.
    pay_d = int(off.get("tier1_shift_pay_delta", 0) or 0)
    hrs_d = int(off.get("tier1_shift_hours_delta", 0) or 0)
    if pay_d or hrs_d:
        me.path = copy.deepcopy(me.path)
        if pay_d:
            me.path["shift_pay"][0] = max(0, int(me.path["shift_pay"][0]) + pay_d)
        if hrs_d:
            me.path["shift_hours"][0] = max(3, int(me.path["shift_hours"][0]) + hrs_d)
        applied.append(f"Tier-1 shifts {pay_d:+d}$" + (f" {hrs_d:+d}h" if hrs_d else ""))
    # Starting rares go straight into the Week-1 deck.
    for c in wiz.dealt_rares:
        if c["id"] in wiz.state["rare_ids"]:
            rc = deck_obj.norm(copy.deepcopy(c)) if (deck_obj is not None and hasattr(deck_obj, "norm")) else copy.deepcopy(c)
            rc["cc_rare"] = True
            if rc.get("cash"):
                rc["cc_rare_base_cash"] = int(rc["cash"])
                rc["cash"] = gcc.scale_starting_rare_cash(rc["cc_rare_base_cash"], 1)
            me.deck.append(rc)
            applied.append(f"Rare: {c['name']}")
    # Starter gear: applied through the seat itself and small hooks (it is not a shop item, so it can't be sold
    # or bought by rivals). Travel flask +1h/week via the deck's hours hook; earbuds +1 Joy via bonus_joy.
    gid = gear.get("id")
    if gid in LIVE_GEAR:
        me.starter_gear_item = dict(gear)      # earbuds: +1 Joy each Sunday now (grindline_gear074), not once
        applied.append(f"Gear: {gear.get('name', gid)}")
    me.cc_bonus_hours = 1 if gid == "sg_travel_mug" else 0
    if deck_obj is not None and me.cc_bonus_hours and not getattr(deck_obj, "_cc_hours_wrapped", False):
        _orig_hm = deck_obj.hours_mod

        def _hm(p, _orig=_orig_hm):
            return _orig(p) + (int(getattr(p, "cc_bonus_hours", 0) or 0) if p is me else 0)
        deck_obj.hours_mod = _hm
        deck_obj._cc_hours_wrapped = True
    me.cc_state = dict(wiz.state)
    me.cc_interview_bonus = (1 if gid == "sg_thrift_blazer" else 0)
    me.cc_t2_interview_bonus = int(off.get("tier2_interview_bonus", 0) or 0)
    me.cc_weekly_rebate = 15 if gid in ("sg_transit_card", "sg_tiffin_lunchbox") else 0
    return applied


def _season_weeks():
    """Act length for starting-rare scaling follows the season (Clock GEM-191): 24, 36, 48; Endless uses its 36-week year."""
    try:
        import sys as _sys
        gm = _sys.modules.get("grindline_modes")
        mode = (gm.ACTIVE.get("mode") if gm else None) or {}
        return int(mode.get("weeks") or mode.get("year_len") or 24)
    except Exception:
        return 24


def rescale_starting_rares(me, week):
    """Act-scale starting-rare cash (50% Act 1, 75% Act 2, full Act 3+). Call at each week open."""
    for pile in (getattr(me, "deck", []), getattr(me, "discard", []), getattr(me, "hand", [])):
        for c in pile:
            if isinstance(c, dict) and c.get("cc_rare") and c.get("cc_rare_base_cash"):
                c["cash"] = gcc.scale_starting_rare_cash(c["cc_rare_base_cash"], week, _season_weeks())


def wrap_interview_bonus(shop_obj, me):
    """Add the blazer's +1 and the High-Visibility offer's +1 (Tier 1 -> 2 only) to the human's interviews."""
    if shop_obj is None or getattr(shop_obj, "_cc_wrapped", False):
        return
    orig = shop_obj.interview_bonus

    def _ib(p):
        b = orig(p)
        if p is me:
            b += int(getattr(me, "cc_interview_bonus", 0) or 0)
            if int(getattr(me, "tier", 1)) == 1:
                b += int(getattr(me, "cc_t2_interview_bonus", 0) or 0)
        return b
    shop_obj.interview_bonus = _ib
    shop_obj._cc_wrapped = True

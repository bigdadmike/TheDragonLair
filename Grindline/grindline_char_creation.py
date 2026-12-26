"""GRINDLINE Opening Title Screen & 7-Step Character Creation Wizard (GEM-145..147 + GEM-156 §B).

Implements Clock's GM v1.0 spec (`GRL_Character-Creation-and-Title-Screen_GM_v1.md`) using
Quill's copy pack (`grindline_char_creation.json`) and Prism's 16 kawaii assets (`art/char_creation/`):
  - Title Screen (`Start New Game`, `Continue`, `Load Game`, `Options`, `Field Guide`, `Quit`)
  - Step 1: Name & Career Path (1 of 8 paths + Roll Crosstown Name)
  - Step 2: First Job Offer (1 of 3 path-specific Tier-1 offers: Steady, High-Visibility, Study-Friendly)
  - Step 3: Choose 2 Starting Rares from 6 dealt Rare cards (Act 1 50% / Act 2 75% / Act 3+ 100% cash scaling)
  - Step 4: Choose 1 of 8 Starter Gear items (`sg_*.png`)
  - Step 5: Choose 1 of 8 Kawaii Board Tokens (`tok_*.png`) + Seat Ring Color (AI rivals claim distinct remainders)
  - Step 6: Secret Dream (Heart Layer preview / preference)
  - Step 7: Season Length (`24w Standard`, `36w Extended`, `Endless`) & Difficulty (`story`, `thick`, `master`) -> Clock In

Bypassed automatically on `--auto`, `--bot`, `--legacy-053`, `--no-setup`, and `--shot-suite` so
all automated tests and 9-way Seeds 1, 2, 7 parity remain byte-identical.
"""
from __future__ import annotations

import json
import os
import random

CROSSTOWN_NAMES = (
    "Alex Rivera", "Jordan Park", "Samira Patel", "Casey Lin",
    "Morgan Reyes", "Riley Bennett", "Taylor Novak", "Parker Sato",      # 0.7.18: no Robin and no Okafor, they are in your life already
    "Avery Chen", "Quinn Morales", "Jamie Kovacs", "Rowan Ellis",
)

TOKEN_ART_ALIASES = {
    "tok_coffee": "tok_coffee.png",
    "tok_duck": "tok_duck.png",
    "tok_briefcase": "tok_briefcase.png",
    "tok_laptop": "tok_laptop.png",
    "tok_wrench": "tok_wrench.png",
    "tok_bodega_cat": "tok_cat.png",
    "tok_cat": "tok_cat.png",
    "tok_sneaker": "tok_sneaker.png",
    "tok_plant": "tok_succulent.png",
    "tok_succulent": "tok_succulent.png",
}

GEAR_ART_ALIASES = {
    "sg_travel_mug": "sg_travel_mug.png",
    "sg_thrift_blazer": "sg_thrift_blazer.png",
    "sg_used_tablet": "sg_used_tablet.png",
    "sg_transit_card": "sg_transit_card.png",
    "sg_earbuds": "sg_earbuds.png",
    "sg_pocket_ledger": "sg_pocket_ledger.png",
    "sg_folding_umbrella": "sg_folding_umbrella.png",
    "sg_tiffin_lunchbox": "sg_tiffin_lunchbox.png",
}

PATH_ORDER = (
    "corporate", "tech", "trades", "healthcare",
    "creator", "finance", "hospitality", "entrepreneur",
)


def load_char_creation_data(here_dir=None):
    base = here_dir or os.path.dirname(os.path.abspath(__file__))
    for cand in (
        os.path.join(base, "grindline_char_creation.json"),
        os.path.join(base, "art", "char_creation", "grindline_char_creation.json"),
    ):
        if os.path.isfile(cand):
            with open(cand, encoding="utf-8") as f:
                return json.load(f)
    return {"job_offers": [], "starter_gear": [], "tokens": []}


def find_char_creation_art(item_id, search_dirs=None):
    fn = TOKEN_ART_ALIASES.get(item_id) or GEAR_ART_ALIASES.get(item_id) or f"{item_id}.png"
    here = os.path.dirname(os.path.abspath(__file__))
    roots = list(search_dirs or []) + [here]
    for r in roots:
        for rel in (
            os.path.join("art", "char_creation", fn),
            os.path.join("Grindline", "art", "char_creation", fn),
            os.path.join("char_creation", fn),
            os.path.join("Drops", "Art", "GRINDLINE", "char_creation", fn),
        ):
            p = os.path.abspath(os.path.join(r, rel))
            if os.path.isfile(p):
                return p
    return None


def inspect_save_slots(here_dir=None):
    base = here_dir or os.path.dirname(os.path.abspath(__file__))
    sdir = os.path.join(base, "saves")
    slots = []
    for key, fname, title in (
        ("autosave", "season.json", "Autosave"),
        ("slot1", "slot_1.json", "Save Slot 1"),
        ("slot2", "slot_2.json", "Save Slot 2"),
        ("slot3", "slot_3.json", "Save Slot 3"),
    ):
        p = os.path.join(sdir, fname)
        info = {"id": key, "title": title, "path": p, "exists": False, "week": 1, "summary": "Empty Slot"}
        if os.path.isfile(p):
            try:
                raw = json.load(open(p, encoding="utf-8"))
                wk = raw.get("week", "?")
                nm = raw.get("player_name", "You")
                pth = str(raw.get("path", "corporate")).title()
                info.update({
                    "exists": True,
                    "week": wk,
                    "summary": f"{nm} · {pth} · Week {wk}",
                })
            except Exception:
                pass
        slots.append(info)
    return slots


def scale_starting_rare_cash(base_cash, week=1, season_weeks=24):
    """Clock GM Guardrail (GEM-191): Starting Rares pay 50% in Act 1, 75% in Act 2, 100% in Acts 3-4.
    The act length follows the season (season_weeks // 4: 6 weeks on 24, 9 on 36, 12 on 48)."""
    val = int(base_cash or 0)
    if val <= 0:
        return val
    act_len = max(1, int(season_weeks or 24) // 4)
    act = min(4, 1 + max(0, int(week or 1) - 1) // act_len)
    if act == 1:
        return int(round(val * 0.50))
    if act == 2:
        return int(round(val * 0.75))
    return val


def scale_starting_rare(card, week=1, season_weeks=24):
    """A copy of a starting rare with every positive cash or income field scaled (cash, passive_weekly, cash_per_hour)."""
    c = dict(card or {})
    for k in ("cash", "passive_weekly", "cash_per_hour"):
        if isinstance(c.get(k), (int, float)) and c[k] > 0:
            full = c[k]
            c[k] = scale_starting_rare_cash(c[k], week, season_weeks)
            if c[k] != full and c.get("text"):        # r2: the card must say what it pays now, not its full price
                c["text"] = str(c["text"]).replace(f"${int(full):,}", f"${int(c[k]):,}", 1)
    return c


def is_weekly_engine_rare(card):
    """Clock GEM-191: rares that pay every week or add regular hours stay out of the week-1 deal (r_angel,
    r_royalty_stream, r_four_day_week); they are still Act 2-4 pack chases."""
    c = card or {}
    return (float(c.get("passive_weekly") or 0) > 0 or float(c.get("regular_hours_delta") or 0) > 0
            or float(c.get("standard_shift_bonus") or 0) > 0
            or float(c.get("hand_size_perm") or c.get("hand_size_delta") or 0) > 0)   # 0.7.7 Clock GEM-199: r_upgrade too


def deal_six_starting_rares(deck_json_data, seed=1):
    rares = [c for c in list((deck_json_data or {}).get("rare") or []) if not is_weekly_engine_rare(c)]
    rng = random.Random(int(seed) * 131 + 17)
    pool = list(rares)
    rng.shuffle(pool)
    return pool[:6]


def load_characters(here=None):
    """0.7.10: grindline_characters.json (who you play, and the rivals' standees)."""
    import json as _json
    p = os.path.join(here or os.path.dirname(os.path.abspath(__file__)), "grindline_characters.json")
    try:
        with open(p, "r", encoding="utf-8") as fh:
            doc = _json.load(fh)
    except Exception:
        return None
    try:                        # GEM-318: the wizard must know every standee the picker shows, or the pick is lost
        import grindline_ui0713_chrome as _chrome
        doc["players"] = _chrome.discover_extra_player_standees(here, doc.get("players"))
    except Exception:
        pass
    return doc


def assign_rival_tokens(player_token_id, cc_data=None):
    all_toks = [t["id"] for t in ((cc_data or {}).get("tokens") or [])] or list(TOKEN_ART_ALIASES.keys())[:8]
    rem = [t for t in all_toks if t != player_token_id]
    defaults = ("tok_wrench", "tok_briefcase", "tok_laptop")
    out = {}
    for rname, pref in zip(("Tanner Vance", "Sloane Mercer", "Devon Cho"), defaults):
        pick = pref if (pref in rem) else (rem[0] if rem else "tok_coffee")
        if pick in rem:
            rem.remove(pick)
        out[rname] = pick
    return out


class CharacterCreationWizard:
    """Deterministic, pure-Python 7-step Character Creation state & structured-menu builder."""

    def __init__(self, game_data, deck_data, cc_data=None, seed=1, default_path="corporate", default_diff="thick"):
        self.game_data = game_data or {}
        self.deck_data = deck_data or {}
        self.cc_data = cc_data or load_char_creation_data()
        self.seed = int(seed or 1)
        self.rng = random.Random(self.seed * 97 + 11)
        self.dealt_rares = deal_six_starting_rares(self.deck_data, self.seed)
        self.state = {
            "player_name": "Alex Rivera",
            "path": default_path if default_path in PATH_ORDER else "corporate",
            "job_offer_id": None,
            "rare_ids": [],
            "starter_gear_id": "sg_travel_mug",
            "token_id": "tok_coffee",
            "character_id": None,
            "ring_color": "gold",
            "season_mode": "standard_24",
            "difficulty": default_diff if default_diff in ("story", "thick", "master") else "thick",
        }
        self._sync_default_offer()

    def _sync_default_offer(self):
        offers = self.offers_for_path(self.state["path"])
        if offers and self.state["job_offer_id"] not in {o["id"] for o in offers}:
            self.state["job_offer_id"] = offers[0]["id"]

    def offers_for_path(self, path_id):
        return [o for o in (self.cc_data.get("job_offers") or []) if o.get("path") == path_id]

    def selected_offer(self):
        for o in self.offers_for_path(self.state["path"]):
            if o["id"] == self.state["job_offer_id"]:
                return o
        offs = self.offers_for_path(self.state["path"])
        return offs[0] if offs else {}

    def selected_gear(self):
        for g in (self.cc_data.get("starter_gear") or []):
            if g["id"] == self.state["starter_gear_id"]:
                return g
        gears = self.cc_data.get("starter_gear") or []
        return gears[0] if gears else {}

    def characters(self):
        """0.7.10: the player characters from grindline_characters.json (empty when the file is missing)."""
        if not hasattr(self, "_chars"):
            self._chars = list((load_characters() or {}).get("players") or [])
        return self._chars

    def selected_character(self):
        for c in self.characters():
            if c["id"] == self.state.get("character_id"):
                return c
        return self.characters()[0] if self.characters() else {}

    def selected_token(self):
        for t in (self.cc_data.get("tokens") or []):
            if t["id"] == self.state["token_id"]:
                return t
        toks = self.cc_data.get("tokens") or []
        return toks[0] if toks else {}

    def build_title_menu(self, has_autosave=False):
        return {
            "id": "title_screen",
            "title": "GRINDLINE · CROSSTOWN TABLETOP EDITION",
            "subtitle": "Climb the ladder, trade the market, and keep a life worth coming home to.",
            "input_mode": "buttons",
            "options": [
                {"key": "new", "label": "Start New Game", "button_label": "Start New Game", "disabled": False},
                {"key": "continue", "label": "Continue", "button_label": "Continue Saved Season",
                 "disabled": (not has_autosave), "disabled_reason": None if has_autosave else "No saved run yet"},
                {"key": "load", "label": "Load Game", "button_label": "Load Save Slot", "disabled": False},
                {"key": "guide", "label": "Field Guide", "button_label": "Field Guide & Rules", "disabled": False},
                {"key": "quit", "label": "Quit", "button_label": "Quit to Desktop", "disabled": False},
            ],
        }

    def build_step_menu(self, step_num):
        paths_cfg = self.game_data.get("paths") or {}
        if step_num == 1:
            opts = []
            for i, pid in enumerate(PATH_ORDER, 1):
                pc = paths_cfg.get(pid) or {}
                pnm = pc.get("name") or pid.title()
                t1 = (pc.get("titles") or ["Entry"])[0]
                t6 = (pc.get("titles") or ["Executive"])[-1]
                opts.append({
                    "key": str(i), "path_id": pid,
                    "label": pnm,
                    "effect": f"{t1} -> {t6}",
                    "button_label": f"{pnm}  ·  {t1} to {t6}",
                    "disabled": False,
                })
            return {
                "id": "cc_step_path",
                "step": 1,
                "title": "CHARACTER CREATION (1/6) · CAREER PATH",
                "subtitle": "Choose one of eight careers.",
                "input_mode": "buttons",
                "options": opts,
            }
        if step_num == 2:
            offs = self.offers_for_path(self.state["path"])
            opts = []
            for i, o in enumerate(offs, 1):
                opts.append({
                    "key": str(i), "offer_id": o["id"],
                    "label": f"{o['title']} @ {o['employer']}",
                    "effect": o["effect_line"],
                    "button_label": f"{o['title']} ({o['employer']})  ·  {o['effect_line']}",
                    "disabled": False,
                })
            return {
                "id": "cc_step_offer",
                "step": 2,
                "title": "CHARACTER CREATION (2/6) · FIRST JOB OFFER",
                "subtitle": "Pick your first job. Its pay and hours last until your first promotion.",
                "input_mode": "buttons",
                "options": opts,
            }
        if step_num == 3:
            picked = list(self.state["rare_ids"])
            need = 2 - len(picked)
            opts = []
            for i, c in enumerate(self.dealt_rares, 1):
                already = c["id"] in picked
                opts.append({
                    "key": str(i), "card_id": c["id"],
                    "label": c["name"],
                    "cost": f"{c.get('hours', 0)}h",
                    "effect": c.get("text", ""),
                    "button_label": ("Selected: " if already else "") + f"{c['name']}  ·  {c.get('text', '')}",
                    "disabled": already,
                    "disabled_reason": "Already picked for your starting deck" if already else None,
                })
            return {
                "id": "cc_step_rares",
                "step": 3,
                "title": f"CHARACTER CREATION (3/6) · PICK {need} STARTING RARE" + ("S" if need != 1 else ""),
                "subtitle": "A season has four acts. Pick two rare cards to start with. The ones that pay cash pay half in Act 1, three-quarters in Act 2, and all of it after that.",
                "input_mode": "buttons",
                "options": opts,
            }
        if step_num == 4:
            opts = []
            for i, g in enumerate(self.cc_data.get("starter_gear") or [], 1):
                opts.append({
                    "key": str(i), "gear_id": g["id"], "art": g.get("art", f"{g['id']}.png"),
                    "label": g["name"],
                    "effect": g["effect_line"],
                    "button_label": f"{g['name']}  ·  {g['effect_line']}",
                    "disabled": False,
                })
            return {
                "id": "cc_step_gear",
                "step": 4,
                "title": "CHARACTER CREATION (4/6) · STARTER GEAR",
                "subtitle": "Choose one everyday item to carry into Week 1.",
                "input_mode": "buttons",
                "options": opts,
            }
        if step_num == 5 and self.characters():
            # 0.7.10 (Michael, Dec 20): you pick who you are, a kawaii standee on a base, not a token
            opts = []
            for i, c in enumerate(self.characters(), 1):
                opts.append({
                    "key": str(i), "character_id": c["id"], "standee": c.get("file"), "label": c.get("label", c["id"]),
                    "effect": c.get("bio", ""), "button_label": f"{c.get('label', c['id'])}  ·  {c.get('bio', '')}",
                    "base_rgb": c.get("base_rgb"), "disabled": False,
                })
            return {
                "id": "cc_step_character",
                "step": 5,
                "title": "CHARACTER CREATION (5/6) · WHO YOU ARE",
                "subtitle": "Pick the standee that walks the board for you. Your name stays the one you chose.",
                "input_mode": "buttons",
                "options": opts,
            }
        if step_num == 5:
            opts = []
            for i, t in enumerate(self.cc_data.get("tokens") or [], 1):
                opts.append({
                    "key": str(i), "token_id": t["id"], "art": TOKEN_ART_ALIASES.get(t["id"], f"{t['id']}.png"),
                    "label": t["name"],
                    "effect": t["bio_line"],
                    "button_label": f"{t['name']}  ·  {t['bio_line']}",
                    "disabled": False,
                })
            return {
                "id": "cc_step_token",
                "step": 5,
                "title": "CHARACTER CREATION (5/6) · BOARD TOKEN",
                "subtitle": "Choose your tabletop token. Rivals claim three remaining tokens automatically.",
                "input_mode": "buttons",
                "options": opts,
            }
        return {
            "id": "cc_step_season",
            "step": 6,
            "title": "CHARACTER CREATION (6/6) · SEASON & DIFFICULTY",
            "subtitle": self.receipt_summary(),
            "input_mode": "buttons",
            "options": [
                {"key": "1", "mode": "standard_24", "diff": "story", "label": "24 Weeks · Story", "button_label": "24 Weeks Standard  ·  Story (+$400 cushion)", "disabled": False},
                {"key": "2", "mode": "standard_24", "diff": "thick", "label": "24 Weeks · In the Thick of It", "button_label": "24 Weeks Standard  ·  In the Thick of It (Default)", "disabled": False},
                {"key": "3", "mode": "standard_24", "diff": "master", "label": "24 Weeks · Master", "button_label": "24 Weeks Standard  ·  Master (-$150 lean start)", "disabled": False},
                {"key": "4", "mode": "extended_36", "diff": "thick", "label": "36 Weeks Extended · Thick", "button_label": "36 Weeks Extended  ·  In the Thick of It", "disabled": False},
                {"key": "5", "mode": "endless", "diff": "thick", "label": "Endless Crosstown · Thick", "button_label": "Endless Mode  ·  Play Past Your First Win", "disabled": False},
            ],
        }

    def apply_step_answer(self, step_num, ans):
        a = str(ans or "1").strip()
        if step_num == 1:
            idx = (int(a) - 1) if a.isdigit() and 1 <= int(a) <= len(PATH_ORDER) else 0
            self.state["path"] = PATH_ORDER[idx]
            self._sync_default_offer()
            return 2
        if step_num == 2:
            offs = self.offers_for_path(self.state["path"])
            idx = (int(a) - 1) if a.isdigit() and 1 <= int(a) <= len(offs) else 0
            if offs:
                self.state["job_offer_id"] = offs[idx]["id"]
            return 3
        if step_num == 3:
            idx = (int(a) - 1) if a.isdigit() and 1 <= int(a) <= len(self.dealt_rares) else 0
            if self.dealt_rares:
                cid = self.dealt_rares[idx]["id"]
                if cid not in self.state["rare_ids"]:
                    self.state["rare_ids"].append(cid)
                else:
                    for c in self.dealt_rares:
                        if c["id"] not in self.state["rare_ids"]:
                            self.state["rare_ids"].append(c["id"])
                            break
            return 3 if len(self.state["rare_ids"]) < 2 else 4
        if step_num == 4:
            gears = self.cc_data.get("starter_gear") or []
            idx = (int(a) - 1) if a.isdigit() and 1 <= int(a) <= len(gears) else 0
            if gears:
                self.state["starter_gear_id"] = gears[idx]["id"]
            return 5
        if step_num == 5 and self.characters():
            chars = self.characters()
            idx = (int(a) - 1) if a.isdigit() and 1 <= int(a) <= len(chars) else 0
            self.state["character_id"] = chars[idx]["id"]
            return 6
        if step_num == 5:
            toks = self.cc_data.get("tokens") or []
            idx = (int(a) - 1) if a.isdigit() and 1 <= int(a) <= len(toks) else 0
            if toks:
                self.state["token_id"] = toks[idx]["id"]
            return 6
        presets = {
            "1": ("standard_24", "story"),
            "2": ("standard_24", "thick"),
            "3": ("standard_24", "master"),
            "4": ("extended_36", "thick"),
            "5": ("endless", "thick"),
        }
        sm, df = presets.get(a, ("standard_24", "thick"))
        self.state["season_mode"] = sm
        self.state["difficulty"] = df
        return 7

    def receipt_summary(self):
        off = self.selected_offer()
        gear = self.selected_gear()
        tok = self.selected_token()
        r_names = [c["name"] for c in self.dealt_rares if c["id"] in self.state["rare_ids"]]
        return (
            f"Path: {self.state['path'].title()}  ·  Offer: {off.get('title', 'Intern')}  ·  "
            f"Rares: {', '.join(r_names) or '2 Rares'}  ·  Gear: {gear.get('name', 'Flask')}  ·  "
            + (f"Character: {self.selected_character().get('label')}" if self.characters() else f"Token: {tok.get('name', 'Coffee Cup')}")
        )

    def apply_to_player(self, player_obj):
        """Apply chosen Job Offer, 2 Starting Rares, and Starter Gear cleanly after Week-1 setup (0 RNG)."""
        if player_obj is None:
            return
        off = self.selected_offer()
        gear = self.selected_gear()
        if off.get("signing_cash"):
            player_obj.cash = float(getattr(player_obj, "cash", 350.0)) + float(off["signing_cash"])
        if off.get("starting_cred") and hasattr(player_obj, "cred_tracks"):
            tracks = list(player_obj.cred_tracks.keys())
            if tracks:
                player_obj.cred_tracks[tracks[0]] = int(player_obj.cred_tracks.get(tracks[0], 0)) + int(off["starting_cred"])
        st_add = int(off.get("starting_standing_delta", 0) or 0) + int(gear.get("starting_standing_delta", 0) or 0)
        if st_add and hasattr(player_obj, "standing"):
            player_obj.standing = min(30, int(getattr(player_obj, "standing", 4)) + st_add)
        for c in self.dealt_rares:
            if c["id"] in self.state["rare_ids"]:
                rc = dict(c)
                rc["char_creation_rare"] = True
                if rc.get("cash"):
                    rc["base_rare_cash"] = rc["cash"]
                if hasattr(player_obj, "deck") and isinstance(player_obj.deck, list):
                    player_obj.deck.append(rc)
        player_obj.char_creation = dict(self.state)
        player_obj.starter_gear_item = dict(gear)
        player_obj.job_offer_item = dict(off)

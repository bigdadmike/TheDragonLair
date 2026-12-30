"""SSGMS Board Game Core Engine v0.1.3 (P1_GEM-791 Flagship 3D + Muse Playtest Balance Polish, Codez).

Implements Gamerz's Flagship Spec v1.1 + Muse's 1,300-game playtest & QA polish:
  - 2 to 6 Heroes (1-4 Humans + 2-5 AI, capped at 6 total).
  - Competitive Mode Track Scaling Fix: in Competitive Race (no assists), tracks stay solo-sized (0 extra icons),
    restoring real Sten Quarry defeats at 4-6 seats; Co-op scales +1 slot per hero above 2.
  - Patrons Once-Per-Hero for Bell Tokens: repeat visits grant minor rest/coin without farming extra Bell Tokens.
  - Visible Bell Schedule: Doom Bell ticks once per round after first Middle Ring entry OR starting at Round 5.
  - Richer Movement Choice: every spin offers full stride OR careful stride (steps - 1, min 1 when steps >= 2);
    Pathfinder / Inner Ring / Cloak also offer counter-clockwise.
  - Subclass Competitive Parity: Bounty-Hunter +1 Trophy applies on Middle & Inner Ring monsters; Rift-Caller keeps
    full hand size in Competitive Mode where assists are disabled.
  - Redesigned d20 Card Pitch: discard ANY card in hand (even non-matching) to add +3 or grant Advantage on the d20.
  - Market Deck Reshuffle + Market Discard Pile so 6-hero tables never starve late; clean base cost returned on banned cards.
  - All 30 encounters reachable on the Three Rings (alternating primary/secondary encounters on shared spaces).
  - Pending Quiet Ending flag (`quiet_ending_ready`) exposed as soon as a hero holds 3 Bell Tokens + Pledge Ring.
"""
from __future__ import annotations

import copy
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(HERE)
DATA_DIR = os.path.join(BASE_DIR, "data")

VERSION = "0.2.1"
RING_NAMES = {"outer": "the Road", "middle": "the Undercroft", "inner": "the Heart"}
OUTER_ROAD_TROPHY_CAP = 3
SYMBOLS = ("iron", "shadow", "spark", "hearth")
STATS = ("might", "guile", "arcana", "resolve")
SYMBOL_TO_STAT = {
    "iron": "might",
    "shadow": "guile",
    "spark": "arcana",
    "hearth": "resolve",
    "any": "resolve",
}

SPINNER_WEDGES = (
    {"index": 0, "id": "w_1", "label": "One Stride", "steps": 1, "special": None},
    {"index": 1, "id": "w_2", "label": "Two Strides", "steps": 2, "special": None},
    {"index": 2, "id": "w_3", "label": "Three Strides", "steps": 3, "special": None},
    {"index": 3, "id": "w_tailwind", "label": "Tailwind", "steps": 2, "special": "tailwind"},
    {"index": 4, "id": "w_4", "label": "Four Strides", "steps": 4, "special": None},
    {"index": 5, "id": "w_5", "label": "Five Strides", "steps": 5, "special": None},
    {"index": 6, "id": "w_crossroads", "label": "Crossroads", "steps": 3, "special": "crossroads"},
    {"index": 7, "id": "w_6", "label": "Six Strides", "steps": 6, "special": None},
)

# 0.2.0 Co-op settings (Gandor's ruling of 2026-12-28 17:08, GEM-810). Competitive is untouched.
RULES_REV = 4
SHOWN_BELLS = 12                      # Oracle 17:23: the player sees twelve bells on every setting
COOP_BELL_COUNTER = {"story": 14, "thick": 12, "master": 10}
# Extra symbols on Undercroft and Heart fights and gates in Co-op, by company size, on top of the older rule.
# Rules rev 2 (hand-over 1): Gandor 17:08. Rules rev 3 (hand-over 2): Gandor 17:52, which travels with the four
# starter cards that changed symbol (vg_04, dv_04, ch_04, wd_04): "never one without the other".
# A save keeps the rev it was started under, and its heroes keep the cards they were dealt.
COOP_DEEP_EXTRA_BY_REV = {2: {4: 2, 5: 1, 6: -1}, 3: {2: 3, 3: 3, 4: 3, 5: 2, 6: -1}}
# Rules rev 4 (0.2.1, Gandor 18:56 and 20:00): Stand your ground; the Road's patrons test at 10 on Co-op Master.
# The deep numbers are rev 3's.
COOP_DEEP_EXTRA_BY_REV[4] = COOP_DEEP_EXTRA_BY_REV[3]
COOP_DEEP_EXTRA = COOP_DEEP_EXTRA_BY_REV[RULES_REV]
ORDINALS = ("", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth",
            "eleventh", "twelfth")


def coop_gate_tokens(n_heroes: int) -> int:
    """Bell Tokens that open the Heart gate early: 2 for a company of two or three, 3 for four or five, 4 for six."""
    return 2 if n_heroes <= 3 else (3 if n_heroes <= 5 else 4)


def shown_bell_for(counter: int, max_bells: int) -> int:
    """Turn the bell counter into the bell the player sees (always out of twelve).
    14 (Story): 1 to 6 as counted, counter 7 and 8 are quiet strokes, 9 to 14 show as 7 to 12.
    10 (Master): two bells have already rung, so shown = counter + 2.  12: as counted."""
    c = max(0, int(counter))
    if max_bells == 14:
        return c if c <= 6 else (6 if c <= 8 else c - 2)
    if max_bells == 10:
        return min(SHOWN_BELLS, c + 2)
    return min(SHOWN_BELLS, c)


DIFFICULTY_DC_DELTA = {
    "story": -1,
    "thick": 0,
    "master": 1,
}

DEFAULT_HERO_NAMES = (
    "Alden", "Bryn", "Corin", "Dara", "Elowen", "Fenn",
    "Garrick", "Hollis", "Ilya", "Jorin", "Kael", "Lark",
)


def load_json_data(filename: str, data_dir: str | None = None) -> dict:
    path = os.path.join(data_dir or DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def load_chronicle(path: str) -> dict:
    if not os.path.isfile(path):
        return {"heroes": {}}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            doc = json.load(fh)
            if isinstance(doc, dict) and isinstance(doc.get("heroes"), dict):
                return doc
    except (OSError, ValueError):
        pass
    return {"heroes": {}}


def save_chronicle(path: str, doc: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=True)


class Hero:
    """One adventurer seat (human or AI) with lineage, class, subclass, deck, gear, and chronicle traits."""

    def __init__(
        self,
        seat: int,
        name: str,
        human: bool,
        lineage: dict,
        cls_def: dict,
        sub_def: dict,
        gear_def: dict,
        chronicle_traits: list[str] | None = None,
        chronicle_xp: int = 0,
        mode: str = "coop",
    ):
        self.seat = int(seat)
        self.name = str(name)
        self.human = bool(human)
        self.lineage_id = lineage["id"]
        self.lineage_name = lineage["name"]
        self.lineage_trait_name = lineage["trait_name"]
        self.lineage_trait_text = lineage["trait_text"]

        self.class_id = cls_def["id"]
        self.class_name = cls_def["name"]
        self.subclass_id = sub_def["id"]
        self.subclass_name = sub_def["name"]
        self.standee_id = sub_def["standee_id"]
        self.bonus_text = sub_def["bonus"]
        self.disadvantage_text = sub_def["disadvantage"]

        self.chronicle_traits = list(chronicle_traits or [])
        self.chronicle_xp = int(chronicle_xp)

        base_hp = int(lineage["max_hp"]) + int(sub_def.get("hp_delta", 0))
        if "ct_01" in self.chronicle_traits:
            base_hp += 1
        self.max_hp = max(5, base_hp)
        self.hp = self.max_hp

        hand_delta = int(sub_def.get("hand_delta", 0))
        # Competitive parity: Rift-Caller keeps full hand size when ally assists are off
        if self.subclass_id == "rift_caller" and mode == "competitive":
            hand_delta = 0
        base_hand = int(lineage["hand_size"]) + hand_delta
        self.base_hand_size = max(3, base_hand)

        if int(sub_def.get("coin_delta", 0)) <= -50:
            start_coin = 0
        else:
            start_coin = max(0, int(lineage["start_coin"]) + int(sub_def.get("coin_delta", 0)))
        if gear_def["id"] == "gear_ledger_charm" and self.subclass_id != "bell_ringer":
            start_coin += 2
        if "ct_02" in self.chronicle_traits and self.subclass_id != "bell_ringer":
            start_coin += 1
        self.coin = start_coin

        self.mods = {st: int(lineage["mods"].get(st, 0)) + int(cls_def["base_mods"].get(st, 0)) for st in STATS}
        for st, val in (gear_def.get("stat_bonus") or {}).items():
            self.mods[st] = self.mods.get(st, 0) + int(val)

        self.gear = [copy.deepcopy(gear_def)]
        self.ring = "outer"
        self.space = 0
        self.trophies = 0
        self.outer_road_trophies_earned = 0
        self.bell_tokens = 0
        self.pledge_ring = False
        self.free_tolls = lineage["id"] == "high_mark"
        self.free_mill_heal = False
        self.drake_clue = False
        self.salt_ward = gear_def["id"] == "gear_bell_salt_pouch"
        self.buckler_ready = gear_def["id"] == "gear_iron_buckler"
        self.unlocked_rings = ["outer"]
        self.completed_patrons = []

        self.lockbreaker_used_rings = []
        self.oathkeeper_used_round = -1
        self.runesmith_lent_turn = False
        self.stoneborn_ward_round = -1
        self.pyre_discards_owed = 0
        self.mire_middle_drawn = False
        self.bargain_used = False

        deck_cards = copy.deepcopy(cls_def["starter_deck"])
        if self.subclass_id == "tinker" and len(deck_cards) > 6:
            deck_cards.pop(0)
        self.draw_pile = deck_cards
        self.hand = []
        self.discard_pile = []

    @property
    def effective_hand_size(self) -> int:
        sz = self.base_hand_size
        if self.subclass_id == "runesmith" and len(self.gear) >= 2:
            sz = max(3, sz - 1)
        return sz

    @property
    def quiet_ending_ready(self) -> bool:
        return self.bell_tokens >= 3 and self.pledge_ring

    def has_fire(self) -> bool:
        if self.lineage_id == "ash_touched" or self.class_id == "channeler":
            return True
        for g in self.gear:
            if "fire" in (g.get("tags") or ()):
                return True
        return any("spark" in c.get("symbols", ()) for c in self.hand)

    def to_dict(self) -> dict:
        return copy.deepcopy(self.__dict__)

    @classmethod
    def from_dict(cls, d: dict) -> "Hero":
        h = cls.__new__(cls)
        h.__dict__.update(copy.deepcopy(d))
        return h


# ---- adventures: each is one pack file; a game remembers which one it is playing ----
DEFAULT_ADVENTURE = "lampfall-1226"
ADVENTURE_ORDER = ("lampfall-1226", "marshbell-1228")
ADVENTURE_PACK_FILES = {
    "lampfall-1226": "lampfall_1226_pack.json",
    "marshbell-1228": "marshbell_1228_pack.json",
}
_WORD_DEFAULTS = {
    "town": "the town", "inn": "the inn", "guardian_short": "the guardian", "below": "the Undercroft",
    "heart_reveal": "The guardian is waiting.",
    "victory_reason": "Beat the guardian in the Heart",
    "twelfth_bell_log": "The twelfth bell has rung.",
    "loss_reason": "The twelfth bell rang before the guardian was beaten.",
    "loss_line": "The twelfth bell has the last word, this time.",
    "win_head": "THE ADVENTURE IS WON",
}


def adventure_id(adventure) -> str:
    """A name the game knows, or the first adventure (old saves carry no name)."""
    return adventure if adventure in ADVENTURE_PACK_FILES else DEFAULT_ADVENTURE


def load_adventure_pack(adventure=None, data_dir: str | None = None) -> dict:
    return load_json_data(ADVENTURE_PACK_FILES[adventure_id(adventure)], data_dir or DATA_DIR)


def adventure_words(pack: dict) -> dict:
    """The few shown lines that belong to one adventure. A pack without them still plays."""
    w = dict(_WORD_DEFAULTS)
    try:
        w["inn"] = str(pack["rings"]["outer"][0]["name"])
        w["guardian_short"] = str(pack["guardian"]["name"]).split(",")[0]
    except (KeyError, IndexError, TypeError):
        pass
    w["seeds"] = [str(pack.get("seed_id", DEFAULT_ADVENTURE))]
    w["places"] = dict(RING_NAMES)
    for k, v in (pack.get("words") or {}).items():
        if k == "seeds" and isinstance(v, list) and v:
            w["seeds"] = [str(x) for x in v]
        elif k == "places" and isinstance(v, dict):
            w["places"].update({rk: str(rv) for rk, rv in v.items() if rk in RING_NAMES and isinstance(rv, str) and rv})
        elif isinstance(v, str) and v:
            w[k] = v
    return w


class SsgmsGame:
    """Deterministic Three-Ring board game rules engine for SsgmsBoardgame v0.1.3."""

    def __init__(
        self,
        hero_specs: list[dict] | None = None,
        mode: str = "coop",
        difficulty: str = "thick",
        seed: str | int = "lampfall-1226",
        data_dir: str | None = None,
        chronicle_path: str | None = None,
        own_dice: bool = False,
        adventure: str | None = None,
    ):
        self.own_dice = bool(own_dice)
        self.adventure = adventure_id(adventure)
        self.data_dir = data_dir or DATA_DIR
        self.classes_doc = load_json_data("ssgms_classes_v1.json", self.data_dir)
        self.market_doc = load_json_data("ssgms_market_v1.json", self.data_dir)
        self.pack = load_adventure_pack(self.adventure, self.data_dir)
        self.words = adventure_words(self.pack)

        self.seed = str(seed or self.pack.get("seed_id") or "lampfall-1226")
        self.rng = random.Random(self.seed)
        self.mode = mode if mode in ("coop", "competitive") else "coop"
        self.difficulty = difficulty if difficulty in DIFFICULTY_DC_DELTA else "thick"
        self.chronicle_path = chronicle_path or os.path.join(BASE_DIR, "saves", "chronicle_v1.json")
        self.chronicle = load_chronicle(self.chronicle_path)

        if not hero_specs:
            hero_specs = self.default_hero_specs(1, 3)
        assert 2 <= len(hero_specs) <= 6, "SsgmsBoardgame supports 2 to 6 total heroes."
        humans = sum(1 for hs in hero_specs if hs.get("human"))
        ais = len(hero_specs) - humans
        if humans > 0:
            assert 1 <= humans <= 4, "Human seats must be between 1 and 4."
        assert 0 <= ais <= 6, "AI seats must be at most 6."

        self.heroes: list[Hero] = []
        for idx, hs in enumerate(hero_specs):
            h = self._build_hero(idx, hs)
            self.rng.shuffle(h.draw_pile)
            extra_r1 = 1 if "ct_07" in h.chronicle_traits else 0
            self._draw_cards(h, h.effective_hand_size + extra_r1)
            self.heroes.append(h)

        self.market_deck = copy.deepcopy(self.market_doc["cards"])
        self.market_discard: list[dict] = []
        self.rng.shuffle(self.market_deck)
        self.market_row: list[dict] = []
        self._refill_market()

        self.round_num = 1
        self.turn_seat = 0
        self.doom_bell = 0
        self.max_bells = int(self.pack.get("doom_bells", 12))
        self.auto_gate_bell = int(self.pack.get("heart_gate_auto_bell", 6))
        self.first_bell_schedule_round = int(self.pack.get("first_bell_schedule_round", 5))
        self.rules_rev = RULES_REV
        self.story_entered_round: int | None = None
        self.gate_tokens = 3
        if self.mode == "coop":
            # The bell carries the setting; the screen always shows twelve (see shown_bell).
            self.gate_tokens = coop_gate_tokens(len(self.heroes))
            self.max_bells = COOP_BELL_COUNTER[self.difficulty]
            if self.difficulty == "master":
                self.first_bell_schedule_round = 1
                self.auto_gate_bell = 5
            if self.difficulty == "story":
                for h in self.heroes:
                    h.coin += 1
        self.bells_active = False
        self.heart_gate_open = False
        self.drake_schedule_bonus = 0
        self.space_visits: dict[str, int] = {}

        self.phase = "spin"
        self.last_spin: dict | None = None
        self.legal_moves: list[dict] = []
        self.active_encounter: dict | None = None
        self.last_d20: dict | None = None
        self.market_bought_turn = False
        self.reverse_step_used = False
        self.finished = False
        self.winner_summary: dict | None = None
        self.log: list[str] = [
            f"Seed {self.seed}: {self.pack['title']} begins at {self.words['inn']} ({len(self.heroes)} heroes, {self.mode})."
        ]

    @classmethod
    def default_hero_specs(cls, num_humans: int = 1, num_ai: int = 3, seed: str = "lampfall-1226", data_dir: str | None = None, salt: str = "") -> list[dict]:
        doc = load_json_data("ssgms_classes_v1.json", data_dir or DATA_DIR)
        r = random.Random(f"chargen|{seed}|{num_humans}|{num_ai}|{salt}")
        total = max(2, min(6, int(num_humans) + int(num_ai)))
        specs = []
        classes = doc["classes"]
        lineages = doc["lineages"]
        gears = doc["starting_gear"]
        # GEM-802: a human seat keeps the class of its seat until the player picks one;
        # every other seat is dealt a class from a seeded shuffle, so no seat always
        # gets the same class. Classes no human seat holds are dealt first.
        human_n = max(0, min(total, int(num_humans)))
        held = {classes[i % len(classes)]["id"] for i in range(human_n)}
        pool = [c for c in classes if c["id"] not in held]
        r.shuffle(pool)
        rest = [c for c in classes if c["id"] in held]
        r.shuffle(rest)
        dealt = pool + rest
        lin_dealt = list(lineages)
        r.shuffle(lin_dealt)
        gear_dealt = list(gears)
        r.shuffle(gear_dealt)
        for i in range(total):
            cdef = classes[i % len(classes)] if i < human_n else dealt[(i - human_n) % len(dealt)]
            sdef = cdef["subclasses"][r.randint(0, 1)]
            ldef = lineages[(i + r.randint(0, 2)) % len(lineages)]
            gdef = gears[(i + r.randint(0, 2)) % len(gears)]
            if i >= human_n:      # 0.2.1: no seat always gets the same lineage or gear (they followed the seat number)
                ldef = lin_dealt[(i - human_n) % len(lin_dealt)]
                gdef = gear_dealt[(i - human_n) % len(gear_dealt)]
            specs.append({
                "name": DEFAULT_HERO_NAMES[i % len(DEFAULT_HERO_NAMES)],
                "human": i < int(num_humans),
                "lineage_id": ldef["id"],
                "class_id": cdef["id"],
                "subclass_id": sdef["id"],
                "gear_id": gdef["id"],
            })
        return specs

    def _build_hero(self, seat: int, spec: dict) -> Hero:
        lin_map = {x["id"]: x for x in self.classes_doc["lineages"]}
        cls_map = {x["id"]: x for x in self.classes_doc["classes"]}
        gear_map = {x["id"]: x for x in self.classes_doc["starting_gear"]}
        lineage = lin_map.get(spec.get("lineage_id"), self.classes_doc["lineages"][seat % 6])
        cls_def = cls_map.get(spec.get("class_id"), self.classes_doc["classes"][seat % 6])
        sub_map = {s["id"]: s for s in cls_def["subclasses"]}
        sub_def = sub_map.get(spec.get("subclass_id"), cls_def["subclasses"][0])
        gear_def = gear_map.get(spec.get("gear_id"), self.classes_doc["starting_gear"][seat % 6])
        nm = str(spec.get("name") or DEFAULT_HERO_NAMES[seat % len(DEFAULT_HERO_NAMES)]).strip()
        rec = (self.chronicle.get("heroes") or {}).get(nm) or {}
        return Hero(
            seat=seat,
            name=nm,
            human=bool(spec.get("human", seat == 0)),
            lineage=lineage,
            cls_def=cls_def,
            sub_def=sub_def,
            gear_def=gear_def,
            chronicle_traits=rec.get("traits", []),
            chronicle_xp=int(rec.get("xp", 0)),
            mode=self.mode,
        )

    @property
    def current_hero(self) -> Hero:
        return self.heroes[self.turn_seat]

    def place_name(self, ring: str, capital: bool = False) -> str:
        """"the Road", "the Undercroft" or "the Warrens", "the Heart": the adventure names its three places."""
        nm = (getattr(self, "words", None) or {}).get("places", RING_NAMES).get(ring, RING_NAMES.get(ring, ring))
        return nm[:1].upper() + nm[1:] if capital else nm

    def any_quiet_ending_ready(self) -> Hero | None:
        return next((h for h in self.heroes if h.quiet_ending_ready), None)

    def is_trailing(self, hero: Hero) -> bool:
        min_t = min(h.trophies for h in self.heroes)
        max_t = max(h.trophies for h in self.heroes)
        return max_t > min_t and hero.trophies == min_t

    def _draw_cards(self, hero: Hero, count: int) -> int:
        drawn = 0
        for _ in range(max(0, int(count))):
            if not hero.draw_pile:
                if not hero.discard_pile:
                    break
                hero.draw_pile = list(hero.discard_pile)
                hero.discard_pile.clear()
                self.rng.shuffle(hero.draw_pile)
            hero.hand.append(hero.draw_pile.pop())
            drawn += 1
        return drawn

    def _refill_market(self) -> None:
        while len(self.market_row) < 4:
            if not self.market_deck:
                if not self.market_discard:
                    # Reshuffle a fresh copy of market archetypes if 6 heroes bought everything
                    self.market_deck = copy.deepcopy(self.market_doc["cards"])
                    self.rng.shuffle(self.market_deck)
                else:
                    self.market_deck = list(self.market_discard)
                    self.market_discard.clear()
                    self.rng.shuffle(self.market_deck)
            if not self.market_deck:
                break
            self.market_row.append(self.market_deck.pop())

    def ring_spaces(self, ring_name: str) -> list[dict]:
        return self.pack["rings"][ring_name]

    def space_info(self, ring_name: str, index: int) -> dict:
        spaces = self.ring_spaces(ring_name)
        return spaces[index % len(spaces)]

    def encounter_by_id(self, enc_id: str) -> dict:
        if enc_id == self.pack["guardian"]["id"]:
            g = copy.deepcopy(self.pack["guardian"])
            g["kind"] = "boss"
            g["ring"] = "inner"
            g["reward"] = {"trophy": 6, "coin": 6}
            g["hazard"] = {"hp": 3}
            return g
        if enc_id == "enc_gate_outer":
            gt = self.pack["gates"]["outer_to_middle"]
            return {
                "id": gt["id"],
                "ring": "outer",
                "name": gt["name"],
                "kind": "gate",
                "target_ring": "middle",
                "standee_id": gt["standee_id"],
                "track": list(gt["track"]),
                "stat": gt["stat"],
                "dc": int(gt["dc"]),
                "toll_coin": int(gt["toll_coin"]),
                "min_trophy": int(gt["min_trophy"]),
                "reward": {"enter_ring": "middle"},
                "hazard": {"hp": 1},
                "flavor": gt.get("flavor", "Stone steps descend beneath Braniaby into cold air."),
            }
        for e in self.pack["encounters"]:
            if e["id"] == enc_id:
                out = copy.deepcopy(e)
                if enc_id == "enc_mid_12":
                    out["target_ring"] = "inner"
                return out
        return copy.deepcopy(self.pack["encounters"][0])

    @property
    def shown_bell(self) -> int:
        """The bell the player sees, out of twelve. Saves hold the counter, never this."""
        return shown_bell_for(self.doom_bell, self.max_bells)

    @property
    def shown_gate_bell(self) -> int:
        return shown_bell_for(self.auto_gate_bell, self.max_bells)

    def scaled_track(self, base_track: list[str], kind: str, ring: str = "outer") -> list[str]:
        """Dynamic Encounter Scaling (Gamerz PLAYTEST-TUNING Section 2.1):
        - Co-op scales +1 slot per hero above 2 (+1 extra on Sten Quarry at 3+ heroes).
        - 0.2.0 Co-op (Gandor 17:52): fights and gates in the Undercroft and the Heart take +3 / +3 / +3 / +2 / -1
          more for a company of 2 / 3 / 4 / 5 / 6. The Road and Sten Quarry stay as they were.
        - Competitive locks encounter and Boss tracks to solo 2-hero length (0 extra icons)."""
        track = list(base_track)
        if self.mode == "coop" and kind in ("fight", "gate", "boss"):
            extra = max(0, len(self.heroes) - 2) + (1 if kind == "boss" and len(self.heroes) >= 3 else 0)
            if getattr(self, "rules_rev", 1) >= 2 and kind in ("fight", "gate") and ring in ("middle", "inner"):
                by_rev = COOP_DEEP_EXTRA_BY_REV.get(min(int(self.rules_rev), RULES_REV), COOP_DEEP_EXTRA)
                extra = max(0, extra + by_rev.get(len(self.heroes), 0))
            cycle = (base_track[0] if base_track else "iron", "any", base_track[-1] if base_track else "hearth", "iron")
            for i in range(extra):
                track.append(cycle[i % len(cycle)])
        return track

    # ------------------------------------------------------------------ Stand your ground (rules rev 4)
    def can_stand_ground(self) -> bool:
        """Gandor, 18:56 Dec 28: a hero who begins the turn on a gate or on the guardian's place may stay and
        face it again without spinning. Before, you had to walk a lap and land on it exactly."""
        if self.finished or self.phase != "spin" or getattr(self, "rules_rev", 1) < 4:
            return False
        hero = self.current_hero
        return self.space_info(hero.ring, hero.space).get("kind") in ("gate", "boss")

    def stand_ground(self) -> dict:
        if not self.can_stand_ground():
            raise ValueError("You can only stand your ground on a gate or on the guardian's place, before you spin.")
        hero = self.current_hero
        sp = self.space_info(hero.ring, hero.space)
        self.last_spin = None
        self.legal_moves = []
        self.reverse_step_used = False
        self.log.append(f"{hero.name} stood their ground at {sp.get('label') or sp['name']}.")
        self._open_space_encounter(hero, sp)
        return self.active_encounter

    # ------------------------------------------------------------------ Spinner & Movement
    def spin_wheel(self, forced_wedge: int | None = None) -> dict:
        if self.finished or self.phase != "spin":
            raise ValueError("Spinner is only available at the start of a move.")
        hero = self.current_hero
        w_idx = int(forced_wedge) % 8 if forced_wedge is not None else self.rng.randrange(8)
        wedge = copy.deepcopy(SPINNER_WEDGES[w_idx])
        steps = int(wedge["steps"])
        why = ""
        if hero.subclass_id == "bulwark" and hero.ring in ("outer", "middle") and steps > 1:
            why = ": a Bulwark is slow above the Heart"
        if hero.subclass_id == "bulwark" and hero.ring in ("outer", "middle"):
            steps = max(1, steps - 1)
        wedge["steps_note"] = why
        if wedge["special"] == "tailwind":
            self._draw_cards(hero, 1)
        wedge["effective_steps"] = steps
        self.last_spin = wedge
        self.legal_moves = self._compute_legal_moves(hero, steps, wedge["special"])
        self.phase = "move"
        self.log.append(f"{hero.name} spun {wedge['label']} ({steps} step{'s' if steps != 1 else ''}{why}).")
        return wedge

    def can_unlock_reverse_step(self) -> tuple[bool, str]:
        if self.finished or self.phase != "move" or not self.last_spin:
            return False, "Spin the brass dial first."
        hero = self.current_hero
        if self.reverse_step_used:
            return False, "Reverse Step is already unlocked this move."
        has_cloak = any(g["id"] == "gear_wayfarer_cloak" for g in hero.gear)
        if hero.subclass_id == "pathfinder" or hero.ring == "inner" or (hero.ring == "outer" and has_cloak) or self.last_spin.get("special") in ("tailwind", "crossroads"):
            return False, "Counter-clockwise movement is already free on this spin."
        if hero.coin < 1:
            return False, "Need 1 Coin to unlock Reverse Step."
        return True, "Spend 1 Coin to unlock counter-clockwise destinations."

    def unlock_reverse_step(self) -> list[dict]:
        ok, why = self.can_unlock_reverse_step()
        if not ok:
            raise ValueError(why)
        hero = self.current_hero
        hero.coin -= 1
        self.reverse_step_used = True
        steps = int(self.last_spin["effective_steps"])
        self.legal_moves = self._compute_legal_moves(hero, steps, self.last_spin.get("special"))
        self.log.append(f"{hero.name} spent 1 Coin for a Reverse Step.")
        return self.legal_moves

    def _compute_legal_moves(self, hero: Hero, steps: int, special: str | None) -> list[dict]:
        spaces = self.ring_spaces(hero.ring)
        n = len(spaces)
        out = []
        seen = set()

        def _add(ring_name: str, idx: int, reason: str):
            key = (ring_name, idx % len(self.ring_spaces(ring_name)))
            if key not in seen:
                seen.add(key)
                sp = self.space_info(key[0], key[1])
                out.append({
                    "ring": key[0],
                    "space": key[1],
                    "name": sp.get("label") or sp["name"],
                    "kind": sp["kind"],
                    "reason": reason,
                })

        # Full stride + Careful stride (steps - 1 when steps >= 2) so almost every turn offers a real destination decision
        _add(hero.ring, (hero.space + steps) % n, f"Full stride ({steps})")
        if steps >= 2:
            _add(hero.ring, (hero.space + steps - 1) % n, f"Careful stride ({steps - 1})")

        has_cloak = any(g["id"] == "gear_wayfarer_cloak" for g in hero.gear)
        free_ccw = (
            hero.subclass_id == "pathfinder"
            or hero.ring == "inner"
            or (hero.ring == "outer" and has_cloak)
            or special in ("tailwind", "crossroads")
            or self.reverse_step_used
        )
        if free_ccw:
            _add(hero.ring, (hero.space - steps) % n, f"Counter-clockwise ({steps})")
            if steps >= 2 and (special in ("tailwind", "crossroads") or self.reverse_step_used):
                _add(hero.ring, (hero.space - (steps - 1)) % n, f"Reverse careful ({steps - 1})")

        if special == "crossroads":
            dirs = (1, -1)
            for d in dirs:
                for k in range(1, steps + 1):
                    idx = (hero.space + d * k) % n
                    if spaces[idx]["kind"] in ("patron", "gate", "boss"):
                        _add(hero.ring, idx, "Crossroads stop")

        cur_sp = self.space_info(hero.ring, hero.space)
        if cur_sp["kind"] == "gate":
            tgt = cur_sp.get("target_ring")
            if tgt and (tgt in hero.unlocked_rings or (tgt == "inner" and self.heart_gate_open)):
                _add(tgt, 0, f"Go down into {self.place_name(tgt)}")

        return out

    def move_to_space(self, ring_name: str, space_index: int) -> dict:
        if self.phase != "move":
            raise ValueError("Hero is not currently choosing a destination.")
        hero = self.current_hero
        choice = next((m for m in self.legal_moves if m["ring"] == ring_name and m["space"] == int(space_index)), None)
        if choice is None:
            raise ValueError("Destination space is not legal for this spin.")
        prev_ring = hero.ring
        hero.ring = choice["ring"]
        hero.space = choice["space"]
        if hero.ring != prev_ring:
            self._on_enter_ring(hero, hero.ring)
        sp = self.space_info(hero.ring, hero.space)
        self.log.append(f"{hero.name} moved to {sp.get('label') or sp['name']} ({self.place_name(hero.ring)}).")
        self._open_space_encounter(hero, sp)
        return self.active_encounter

    def _on_enter_ring(self, hero: Hero, new_ring: str) -> None:
        if new_ring not in hero.unlocked_rings:
            hero.unlocked_rings.append(new_ring)
        if new_ring == "middle":
            if (getattr(self, "rules_rev", 1) >= 2 and self.mode == "coop" and self.difficulty == "story"
                    and not self.bells_active):
                # Story-heavy: the bell waits one full round after the first hero goes down.
                if self.story_entered_round is None:
                    self.story_entered_round = self.round_num
                    self.log.append(f"First boots in {self.words['below']}. {self.words['town']}'s bell holds its breath for one more round.")
            elif not self.bells_active:
                self.bells_active = True
                self.doom_bell = max(1, self.doom_bell + 1)
                self.log.append(f"First boots in {self.words['below']}: {self.words['town']}'s bell tolls ({self.shown_bell} of {SHOWN_BELLS}).")
            if hero.lineage_id == "mire_kin" and not hero.mire_middle_drawn:
                hero.mire_middle_drawn = True
                self._draw_cards(hero, 1)
        elif new_ring == "inner":
            self.log.append(f"{hero.name} crossed into the Heart. {self.words['heart_reveal']}")

    # ------------------------------------------------------------------ Encounters, Tracks & d20
    def _open_space_encounter(self, hero: Hero, sp: dict) -> None:
        visit_cnt = self.space_visits.get(sp["id"], 0)
        self.space_visits[sp["id"]] = visit_cnt + 1

        if sp["kind"] == "patron":
            pdef = next(p for p in self.pack["patrons"] if p["id"] == sp["patron_id"])
            already_done = pdef["id"] in hero.completed_patrons
            sym = pdef["quest_cost"].get("symbol", "hearth")
            coin_cost = 0 if already_done else int(pdef["quest_cost"].get("coin", 0))
            trophy_cost = 0 if already_done else int(pdef["quest_cost"].get("trophy", 0))
            if not already_done and hero.subclass_id == "bell_ringer":
                coin_cost = max(0, coin_cost - 1)
            if not already_done and self.is_trailing(hero):
                coin_cost = coin_cost // 2
            self.active_encounter = {
                "id": pdef["id"],
                "name": pdef["name"] + (" (Revisit)" if already_done else ""),
                "kind": "patron",
                "ring": hero.ring,
                "standee_id": pdef["standee_id"],
                "double_height": False,
                "track": [sym] if not (hero.subclass_id == "bell_ringer" and coin_cost == 0 and trophy_cost == 0 and not already_done) else [],
                "cleared": 0,
                "stat": SYMBOL_TO_STAT.get(sym, "resolve"),
                "dc": 10 + DIFFICULTY_DC_DELTA[self.difficulty]
                      - (1 if (getattr(self, "rules_rev", 1) >= 4 and self.mode == "coop" and self.difficulty == "master"
                               and hero.ring == "outer") else 0),
                "coin_cost": coin_cost,
                "trophy_cost": trophy_cost,
                "already_done": already_done,
                "patron_def": copy.deepcopy(pdef),
                "boost_bonus": 0,
                "advantage": False,
                "cards_played": 0,
                "assisted": False,
                "resolved": False,
                "patron_lore": f"{pdef.get('trait', '')}: {pdef.get('want', '')}".strip(": "),
                "flavor": "Repeat visit: clear symbol for +1 Coin and +1 HP (Bell Token already earned)." if already_done else pdef["boon"]["text"],
            }
            self.phase = "encounter"
            if not self.active_encounter["track"]:
                self._complete_patron_quest()
            return

        chosen_enc_id = sp["alt_enc_id"] if (sp.get("alt_enc_id") and visit_cnt % 2 == 1) else sp["enc_id"]
        enc = self.encounter_by_id(chosen_enc_id)
        track = self.scaled_track(enc["track"], enc["kind"], hero.ring)
        dc = int(enc["dc"]) + DIFFICULTY_DC_DELTA[self.difficulty]
        dc_notes: list[str] = []      # what moved the number to beat, for the line under the d20 buttons
        if getattr(self, "rules_rev", 1) >= 2 and self.mode == "coop" and self.difficulty == "master" and hero.ring == "outer":
            dc -= 1  # Co-op Master is 1 harder in the Undercroft and the Heart only
        if hero.lineage_id == "hollow_born" and "wight" in enc["name"].lower():
            dc -= 1
        if enc["kind"] == "boss":
            dc += self.drake_schedule_bonus
            if self.drake_schedule_bonus:
                dc_notes.append(f"{self.drake_schedule_bonus} more since the bell opened the Three Keyholes")
            if hero.drake_clue:
                dc -= 2
                dc_notes.append("2 less for what a patron told you")
                enc["stat"] = enc.get("counter_stat", "arcana")
            aura_lim = int(enc.get("coin_aura_limit", 6))
            if hero.subclass_id == "cutpurse":
                aura_lim -= 1
            if "ct_11" in hero.chronicle_traits:
                aura_lim += 2
            if hero.coin > aura_lim:
                dc += 1
                dc_notes.append(f"1 more because you carry {hero.coin} Coin (more than {aura_lim})")

        auto_cleared = 0
        if hero.subclass_id == "lockbreaker" and enc["kind"] in ("trap", "gate") and hero.ring not in hero.lockbreaker_used_rings:
            hero.lockbreaker_used_rings.append(hero.ring)
            auto_cleared = min(1, len(track))
            self.log.append(f"{hero.name} (Lockbreaker) bypassed the first {enc['kind']} ward.")

        self.active_encounter = {
            "id": enc["id"],
            "name": enc["name"],
            "kind": enc["kind"],
            "target_ring": enc.get("target_ring"),
            "ring": hero.ring,
            "standee_id": enc["standee_id"],
            "double_height": bool(enc.get("double_height", enc["id"] == self.pack["guardian"]["id"])),
            "track": track,
            "cleared": auto_cleared,
            "stat": enc["stat"],
            "dc": max(6, dc),
            "toll_coin": enc.get("toll_coin"),
            "min_trophy": enc.get("min_trophy"),
            "dc_notes": dc_notes,
            "reward": copy.deepcopy(enc.get("reward") or {}),
            "hazard": copy.deepcopy(enc.get("hazard") or {}),
            "boost_bonus": 0,
            "advantage": False,
            "cards_played": 0,
            "assisted": False,
            "resolved": False,
            "room_feature": enc.get("room_feature", ""),
            "flavor": enc.get("flavor", ""),
        }
        self.phase = "encounter"
        if self.active_encounter["cleared"] >= len(self.active_encounter["track"]) and enc["kind"] != "patron":
            self._complete_encounter_success("Track bypassed cleanly.")

    def can_seat_assist(self, seat: int) -> tuple[bool, str]:
        if self.phase != "encounter" or not self.active_encounter:
            return False, "No active encounter."
        if seat == self.turn_seat:
            return True, "Active hero."
        if self.mode == "competitive":
            return False, "Ally assists are disabled in Competitive Race mode."
        ally = self.heroes[seat]
        hero = self.current_hero
        if ally.subclass_id == "rift_caller":
            return True, "A Rift-Caller can help from anywhere."
        if any(c.get("any_ring") for c in ally.hand):
            return True, "A Signal card reaches anywhere on the board."
        if ally.subclass_id == "lockbreaker" and ally.ring != hero.ring:
            return False, "A Lockbreaker can only help where they stand."
        if ally.ring != hero.ring:
            return False, "An ally has to be in the same place to help."
        return True, "An ally in the same place can help."

    def can_card_be_played_by_seat(self, seat: int, card: dict, needed: str) -> tuple[bool, str]:
        ok_seat, why = self.can_seat_assist(seat)
        if not ok_seat:
            return False, why
        actor = self.heroes[int(seat)]
        if actor.seat != self.turn_seat:
            same_ring = actor.ring == self.current_hero.ring
            reaches = same_ring or actor.subclass_id == "rift_caller" or bool(card.get("any_ring"))
            if not reaches:
                return False, "Only Signal cards and Rift-Callers can help from another place."
            if not same_ring and not (card.get("assist") or card.get("any_ring") or actor.subclass_id == "rift_caller"):
                return False, "Helping from another place needs an Assist card."
        if not self.card_matches_symbol(card, needed):
            return False, f"Next track slot requires {needed.upper()}."
        return True, "Ready to play."

    def next_needed_symbol(self) -> str | None:
        ae = self.active_encounter
        if not ae or ae["cleared"] >= len(ae["track"]):
            return None
        return ae["track"][ae["cleared"]]

    def card_matches_symbol(self, card: dict, needed: str) -> bool:
        syms = card.get("symbols") or ()
        if needed == "any" or "any" in syms:
            return True
        return needed in syms

    def play_track_card(self, seat: int, hand_index: int, pyre_double: bool = False) -> dict:
        if self.phase != "encounter" or not self.active_encounter:
            raise ValueError("No encounter track is open.")
        ae = self.active_encounter
        needed = self.next_needed_symbol()
        if needed is None:
            raise ValueError("All track symbols are already cleared.")
        actor = self.heroes[int(seat)]
        card = actor.hand[int(hand_index)]
        ok_play, why = self.can_card_be_played_by_seat(actor.seat, card, needed)
        if not ok_play:
            raise ValueError(why)

        actor.hand.pop(int(hand_index))
        actor.discard_pile.append(card)

        icons = len(card["symbols"]) if all(s == needed or s == "any" for s in card["symbols"]) and len(card["symbols"]) == 2 and card.get("id", "").startswith("mk_") else 1
        if actor.seat == self.turn_seat and actor.subclass_id == "breaker" and ae["cards_played"] == 0 and ae["kind"] in ("fight", "boss") and "iron" in card["symbols"]:
            icons += 1
        if actor.seat == self.turn_seat and actor.subclass_id == "pyre_weaver" and pyre_double and "spark" in card["symbols"] and ae["kind"] in ("fight", "boss"):
            icons = max(icons, 2)
            actor.pyre_discards_owed += 1
        if actor.seat == self.turn_seat and actor.subclass_id == "oathkeeper" and not ae["assisted"] and needed == "iron" and icons > 1:
            icons -= 1

        if actor.seat != self.turn_seat:
            ae["assisted"] = True

        ae["cards_played"] += 1
        cleared_now = 0
        while icons > 0 and ae["cleared"] < len(ae["track"]):
            cur_sym = ae["track"][ae["cleared"]]
            if cur_sym == needed or needed == "any" or self.card_matches_symbol(card, cur_sym):
                ae["cleared"] += 1
                cleared_now += 1
                if actor.subclass_id == "cutpurse" and cur_sym == "shadow":
                    actor.coin += 1
                icons -= 1
            else:
                break

        if card.get("id") == "mk_iron_07":
            actor.hp = min(actor.max_hp, actor.hp + 1)
        elif card.get("id") == "mk_hearth_01":
            actor.hp = min(actor.max_hp, actor.hp + 2)
        elif card.get("id") == "mk_shadow_06":
            actor.coin += 1
        elif card.get("id") == "mk_spark_06":
            self._draw_cards(actor, 1)

        self.log.append(f"{actor.name} played {card['name']} (cleared {cleared_now} symbol{'s' if cleared_now != 1 else ''}).")
        if ae["cleared"] >= len(ae["track"]):
            if ae["kind"] == "patron":
                self._complete_patron_quest()
            else:
                self._complete_encounter_success("Every symbol cleared.")
        return ae

    def boost_d20_with_card(self, seat: int, hand_index: int, mode: str = "plus3") -> dict:
        """Redesigned d20 Card Pitch (Muse Finding #6/#8): pitch ANY card (including off-symbol dead cards)
        for +3 or Advantage on the d20, making pitching a real tactical outlet for non-matching cards."""
        if self.phase != "encounter" or not self.active_encounter:
            raise ValueError("No encounter open for d20 boost.")
        ae = self.active_encounter
        actor = self.heroes[int(seat)]
        ok_assist, why = self.can_seat_assist(actor.seat)
        if not ok_assist:
            raise ValueError(why)
        card = actor.hand[int(hand_index)]
        if actor.seat != self.turn_seat:
            same_ring = actor.ring == self.current_hero.ring
            if not (same_ring or actor.subclass_id == "rift_caller" or card.get("any_ring")):
                raise ValueError("Helping from another place needs a Rift-Caller or a Signal card.")
        actor.hand.pop(int(hand_index))
        actor.discard_pile.append(card)
        if actor.seat != self.turn_seat:
            ae["assisted"] = True
        if mode == "advantage":
            ae["advantage"] = True
            self.log.append(f"{actor.name} pitched {card['name']} for d20 Advantage.")
        else:
            ae["boost_bonus"] += int(card.get("boost", 3))
            self.log.append(f"{actor.name} pitched {card['name']} for +{card.get('boost', 3)} on the d20.")
        return ae

    def pay_gate_or_patron(self) -> dict:
        if self.phase != "encounter" or not self.active_encounter:
            raise ValueError("No encounter open.")
        ae = self.active_encounter
        hero = self.current_hero
        if ae["kind"] == "patron":
            if ae["cleared"] < len(ae["track"]):
                raise ValueError("Clear the Patron's symbol first, or roll a Resolve check.")
            return self._complete_patron_quest()
        if ae["kind"] != "gate":
            raise ValueError("Only Gates and Patrons accept direct toll/token completion.")
        tgt = ae.get("target_ring")
        if tgt == "middle":
            toll = 0 if hero.free_tolls else int(ae.get("toll_coin") or 2)
            if hero.coin >= toll:
                hero.coin -= toll
                if toll == 0:
                    return self._complete_encounter_success("The stair toll was waived.")
                return self._complete_encounter_success(f"Paid {toll} Coin stair toll.")
            if hero.trophies >= int(ae.get("min_trophy") or 2):
                return self._complete_encounter_success("Presented Road trophies at the portcullis.")
            raise ValueError(f"Need 2 Coin or 2 Trophies to open {ae.get('name', 'the stair')} without testing.")
        if tgt == "inner":
            if self.heart_gate_open:
                return self._complete_encounter_success("The Three Keyholes already stood open.")
            need = int(getattr(self, "gate_tokens", 3))
            if hero.bell_tokens >= need:
                return self._complete_encounter_success(f"{need} Bell Tokens opened the Three Keyholes.")
            missing = need - hero.bell_tokens
            if hero.hp > missing:
                hero.hp -= missing
                return self._complete_encounter_success(f"Forced the Three Keyholes early (-{missing} HP).")
            raise ValueError("Not enough HP to force the Three Keyholes early.")
        raise ValueError("Unknown gate target.")

    def d20_bonus_parts(self, hero: "Hero | None" = None, ae: dict | None = None) -> list[tuple[str, int]]:
        """Everything that is added to the d20 for this hero at this meeting, each part with its name.
        The roll adds these up; the table shows them, so the number on the button is the number rolled with.
        (Found in the third hand game: the button showed the skill alone and the roll added more.)"""
        hero = hero or self.current_hero
        ae = ae or self.active_encounter or {}
        stat = ae.get("stat", "might")
        parts: list[tuple[str, int]] = [(stat.title(), int(hero.mods.get(stat, 0)))]
        if int(ae.get("boost_bonus", 0)):
            parts.append(("pitched card", int(ae["boost_bonus"])))
        if self.is_trailing(hero) and hero.ring in ("outer", "middle"):
            parts.append(("fewest Trophies, catching up", 2))
        elif hero.ring == "outer" and hero.lineage_id == "wayfarer_kin":
            parts.append((hero.lineage_trait_name, 1))
        if any(g["id"] == "gear_lockpick_roll" for g in hero.gear) and ae.get("kind") == "trap":
            parts.append(("Brass Lockpick Roll on a trap", 2))
        feat_names = {t["id"]: t["name"] for t in self.classes_doc.get("chronicle_traits", [])}
        if "ct_03" in hero.chronicle_traits and ae.get("kind") == "gate" and stat == "might":
            parts.append((feat_names.get("ct_03", "feat"), 1))
        if "ct_04" in hero.chronicle_traits and ae.get("kind") == "trap" and stat == "guile":
            parts.append((feat_names.get("ct_04", "feat"), 1))
        if "ct_05" in hero.chronicle_traits and hero.ring == "inner" and stat == "arcana":
            parts.append((feat_names.get("ct_05", "feat"), 1))
        if "ct_06" in hero.chronicle_traits and ae.get("kind") == "patron" and stat == "resolve":
            parts.append((feat_names.get("ct_06", "feat"), 1))
        if "ct_12" in hero.chronicle_traits and hero.ring == "inner":
            parts.append((feat_names.get("ct_12", "feat"), 1))
        return parts

    def roll_d20_gambit(self, forced_rolls: tuple[int, ...] | None = None) -> dict:
        if self.phase != "encounter" or not self.active_encounter:
            raise ValueError("No active encounter for a d20 roll.")
        ae = self.active_encounter
        hero = self.current_hero
        stat = ae["stat"]
        r1 = int(forced_rolls[0]) if forced_rolls else self.rng.randint(1, 20)
        r2 = int(forced_rolls[1]) if (forced_rolls and len(forced_rolls) > 1) else self.rng.randint(1, 20)
        raw = max(r1, r2) if ae.get("advantage") else r1
        both = f", the higher of {r1} and {r2}" if ae.get("advantage") else ""     # Bosun: show both dice

        mod = sum(v for _label, v in self.d20_bonus_parts(hero, ae))

        dc = int(ae["dc"])
        total = raw + mod
        is_troll = "troll" in ae["name"].lower()
        tie_fails = is_troll and not hero.has_fire()
        ok = raw == 20 or (raw != 1 and (total > dc if tie_fails else total >= dc))

        ae["rolled"] = True
        self.last_d20 = {
            "hero": hero.name,
            "raw": raw,
            "rolls": [r1, r2] if ae.get("advantage") else [r1],
            "stat": stat,
            "mod": mod,
            "dc": dc,
            "total": total,
            "ok": ok,
            "nat20": raw == 20,
            "nat1": raw == 1,
        }
        ae["boost_bonus"] = 0
        ae["advantage"] = False

        if ok:
            clear_cnt = 2 if raw == 20 else 1
            ae["cleared"] = min(len(ae["track"]), ae["cleared"] + max(1, clear_cnt))
            if raw == 20:
                hero.coin += 1
                self._draw_cards(hero, 1)
            self.log.append(f"{hero.name} rolled d20={raw}{both} ({total} vs {dc} {stat.title()}): success.")
            if ae["cleared"] >= len(ae["track"]):
                if ae["kind"] == "patron":
                    self._complete_patron_quest()
                else:
                    self._complete_encounter_success("The d20 carried it.")
        else:
            self.log.append(f"{hero.name} rolled d20={raw}{both} ({total} vs {dc} {stat.title()}): setback.")
            self._apply_hazard(hero, ae, nat1=(raw == 1))
        return self.last_d20

    def _complete_patron_quest(self) -> dict:
        ae = self.active_encounter
        hero = self.current_hero
        pdef = ae["patron_def"]
        if ae.get("already_done"):
            hero.coin += 1
            hero.hp = min(hero.max_hp, hero.hp + 1)
            ae["resolved"] = True
            self.phase = "market"
            self.log.append(f"{hero.name} revisited {pdef['name']} (+1 Coin, +1 HP; Bell Token already claimed).")
            return ae
        if hero.coin < ae["coin_cost"] or hero.trophies < ae["trophy_cost"]:
            hero.hp = min(hero.max_hp, hero.hp + 1)
            ae["resolved"] = True
            self.phase = "market"
            self.log.append(f"{hero.name} rested by {pdef['name']} (+1 HP; offering still needed for Bell Token).")
            return ae
        hero.coin -= ae["coin_cost"]
        hero.trophies -= ae["trophy_cost"]
        boon = pdef["boon"]
        hero.bell_tokens += int(pdef.get("bell_reward", 1))
        hero.coin += int(boon.get("coin", 0))
        if boon.get("heal"):
            hero.hp = min(hero.max_hp, hero.hp + int(boon["heal"]))
        if boon.get("draw"):
            self._draw_cards(hero, int(boon["draw"]))
        if boon.get("free_tolls"):
            hero.free_tolls = True
        if boon.get("free_mill_heal"):
            hero.free_mill_heal = True
        if boon.get("drake_clue"):
            hero.drake_clue = True
        if boon.get("salt_ward"):
            hero.salt_ward = True
        hero.completed_patrons.append(pdef["id"])
        ae["resolved"] = True
        self.phase = "market"
        paid = []
        if ae["coin_cost"]:
            paid.append(f"gave {ae['coin_cost']} Coin")
        if ae["trophy_cost"]:
            paid.append(f"gave {ae['trophy_cost']} Trophy")
        paid.append("+1 Bell Token")
        self.log.append(f"{hero.name} fulfilled {pdef['name']}'s quest ({', '.join(paid)}).")
        if hero.quiet_ending_ready:
            self.log.append(f"{hero.name} now holds 3 Bell Tokens and the Pledge Ring: Quiet Ending banked for Bell 12.")
        return ae

    def _complete_encounter_success(self, note: str) -> dict:
        ae = self.active_encounter
        hero = self.current_hero
        rew = ae.get("reward") or {}
        hero.coin += int(rew.get("coin", 0))
        t_gain = int(rew.get("trophy", 0))
        if t_gain > 0 and ae["kind"] in ("fight", "trap", "event"):
            if hero.ring == "outer" and ae["kind"] == "fight":
                rem_cap = max(0, OUTER_ROAD_TROPHY_CAP - getattr(hero, "outer_road_trophies_earned", 0))
                t_gain = min(t_gain, rem_cap)
                hero.outer_road_trophies_earned = getattr(hero, "outer_road_trophies_earned", 0) + t_gain
            elif hero.ring == "middle" and ae["kind"] == "fight":
                t_gain = max(2, t_gain) + 1
            elif hero.ring == "inner" and ae["kind"] == "fight":
                t_gain = max(3, t_gain) + 2
        if t_gain and hero.subclass_id == "bounty_hunter" and ae["kind"] in ("fight", "boss") and hero.ring in ("middle", "inner"):
            t_gain += 1
        if hero.subclass_id == "cutpurse" and hero.ring == "outer" and ae["kind"] == "fight":
            hero.coin += 1
        hero.trophies += t_gain
        hero.bell_tokens += int(rew.get("bell", 0))
        was_quiet = hero.quiet_ending_ready
        if rew.get("pledge_ring"):
            if not hero.pledge_ring:
                self.log.append(self.words.get("pledge_line") or "The Pledge Ring. With three Bell Tokens, it ends this quietly.")
            hero.pledge_ring = True
        if not was_quiet and hero.quiet_ending_ready:
            self.log.append(f"{hero.name} holds 3 Bell Tokens and the Pledge Ring: Quiet Ending banked for Bell 12.")
        if rew.get("heal"):
            hero.hp = min(hero.max_hp, hero.hp + int(rew["heal"]))
        if ae["id"] == "enc_road_08" and hero.free_mill_heal:
            hero.hp = hero.max_hp
        if rew.get("draw"):
            self._draw_cards(hero, int(rew["draw"]))
        if ae.get("hazard", {}).get("bell_tick"):
            self._tick_doom_bell((self.words.get("second_bell") or "{name} disturbed the hoard").format(name=hero.name), again=True)
        if rew.get("enter_ring"):
            tgt = rew["enter_ring"]
            hero.ring = tgt
            hero.space = 0
            self._on_enter_ring(hero, tgt)

        ae["resolved"] = True
        self.log.append(f"{hero.name} overcame {ae['name']}: {note}")

        if ae["kind"] == "boss":
            self._record_victory(hero, reason=self.words["victory_reason"])
            return ae

        self.phase = "market"
        return ae

    def _apply_hazard(self, hero: Hero, ae: dict, nat1: bool = False) -> None:
        haz = ae.get("hazard") or {}
        dmg = int(haz.get("hp", 1 if nat1 else 0))
        if ae["kind"] == "trap" and hero.ring == "middle" and hero.subclass_id == "bell_ringer":
            dmg += 1
        if ae["kind"] == "trap" and hero.lineage_id == "stoneborn" and hero.stoneborn_ward_round != self.round_num:
            hero.stoneborn_ward_round = self.round_num
            dmg = max(0, dmg - 1)
        if "ghoul" in ae["name"].lower() and hero.salt_ward:
            hero.salt_ward = False
            dmg = 0
            self.log.append(f"{hero.name}'s Salt Ward turned the ghoul back.")
        if dmg > 0 and ae["kind"] in ("fight", "boss") and hero.buckler_ready:
            hero.buckler_ready = False
            dmg = max(0, dmg - 1)
        if dmg > 0 and self.mode == "coop":
            protector = next(
                (h for h in self.heroes if h.seat != hero.seat and h.ring == hero.ring and h.subclass_id == "bulwark" and h.hp > 3),
                None,
            )
            if protector is not None:
                protector.hp -= 1
                dmg -= 1
                self.log.append(f"{protector.name} (Bulwark) absorbed 1 wound for {hero.name}.")

        hero.coin = max(0, hero.coin - int(haz.get("coin", 0)))
        hero.hp -= max(0, dmg)
        if nat1 and self.bells_active and not self.finished:
            self.log.append("Natural 1 echoes up the bell-shaft.")

        if hero.hp <= 0:
            hero.hp = hero.max_hp
            hero.ring = "outer"
            hero.space = 0
            hero.coin = hero.coin // 2
            hero.trophies = max(0, hero.trophies - 1)
            self.log.append(f"{hero.name} fell and woke at {self.words['inn']} (no elimination; kept gear and deck).")

        ae["resolved"] = True
        if not self.finished:
            self.phase = "market"

    # ------------------------------------------------------------------ Market, Allies & End Turn
    def market_card_cost(self, hero: Hero, card: dict, to_top: bool = False) -> tuple[int, str | None]:
        """Return (display_cost, ban_reason) -- never returns a 99 sentinel price (Muse QA Fix #2/#8)."""
        cost = int(card["cost"])
        if hero.subclass_id == "pathfinder":
            cost += 1
        if hero.subclass_id == "tinker":
            cost = max(1, cost - 1)
        if "ct_08" in hero.chronicle_traits and not hero.bargain_used:
            cost = max(1, cost - 1)
        if to_top and hero.subclass_id != "tinker":
            cost += 1
        if hero.subclass_id == "breaker" and "hearth" in card.get("symbols", ()):
            return cost, "Breaker Oath: no Hearth cards"
        return cost, None

    def buy_market_card(self, row_index: int, to_top: bool = False) -> dict:
        if self.phase != "market":
            raise ValueError("Market Row purchases happen after resolving your space.")
        if self.market_bought_turn:
            raise ValueError("Only one Market Row purchase per turn.")
        hero = self.current_hero
        card = self.market_row[int(row_index)]
        cost, ban = self.market_card_cost(hero, card, to_top=to_top)
        if ban:
            raise ValueError(ban)
        if hero.coin < cost:
            raise ValueError(f"Need {cost} Coin (you have {hero.coin}).")
        hero.coin -= cost
        if "ct_08" in hero.chronicle_traits and not hero.bargain_used:
            hero.bargain_used = True
        bought = self.market_row.pop(int(row_index))
        if to_top or hero.subclass_id == "tinker":
            hero.draw_pile.append(bought)
        else:
            hero.discard_pile.append(bought)
        self._refill_market()
        self.market_bought_turn = True
        self.log.append(f"{hero.name} bought {bought['name']} ({cost} Coin).")
        return bought

    def use_oathkeeper_heal(self, ward_seat: int, target_seat: int) -> None:
        warden = self.heroes[int(ward_seat)]
        target = self.heroes[int(target_seat)]
        if warden.subclass_id != "oathkeeper":
            raise ValueError("Only an Oathkeeper can use this blessing.")
        if warden.oathkeeper_used_round == self.round_num:
            raise ValueError("Oathkeeper heal was already used this round.")
        if warden.ring != target.ring:
            raise ValueError("That ally has to be in the same place.")
        if target.subclass_id == "bounty_hunter" and self.phase == "encounter":
            raise ValueError("Bounty-Hunter cannot be healed by allies during combat.")
        warden.oathkeeper_used_round = self.round_num
        target.hp = min(target.max_hp, target.hp + 1)
        self.log.append(f"{warden.name} (Oathkeeper) mended 1 HP on {target.name}.")

    def runesmith_lend_card(self, smith_seat: int, hand_idx: int, target_seat: int) -> None:
        smith = self.heroes[int(smith_seat)]
        target = self.heroes[int(target_seat)]
        if smith.subclass_id != "runesmith":
            raise ValueError("Only a Runesmith can lend a card.")
        if smith.runesmith_lent_turn or smith.ring != target.ring or smith.seat == target.seat:
            raise ValueError("A Runesmith may lend 1 card a turn to an ally in the same place.")
        card = smith.hand.pop(int(hand_idx))
        target.hand.append(card)
        smith.runesmith_lent_turn = True
        self.log.append(f"{smith.name} (Runesmith) lent {card['name']} to {target.name}.")

    def end_turn(self) -> None:
        if self.finished:
            return
        hero = self.current_hero
        while hero.pyre_discards_owed > 0 and hero.hand:
            hero.discard_pile.append(hero.hand.pop(0))
            hero.pyre_discards_owed -= 1
        hero.pyre_discards_owed = 0
        hero.runesmith_lent_turn = False

        if len(hero.hand) < hero.effective_hand_size:
            self._draw_cards(hero, hero.effective_hand_size - len(hero.hand))

        self.active_encounter = None
        self.legal_moves = []
        self.last_spin = None
        self.market_bought_turn = False
        self.reverse_step_used = False

        next_seat = (self.turn_seat + 1) % len(self.heroes)
        if next_seat == 0:
            self._end_full_round()
        if not self.finished:
            self.turn_seat = next_seat
            self.phase = "spin"

    def _tick_doom_bell(self, source: str, again: bool = False) -> None:
        if self.finished:
            return
        self.bells_active = True
        before = self.shown_bell
        self.doom_bell = min(self.max_bells, self.doom_bell + 1)
        if self.shown_bell == before and self.doom_bell < self.max_bells:
            # Story-heavy: two quiet strokes after the Keyholes open. The counter moves; no new bell lights.
            self.log.append(f"{source}: the bell falls quiet. No new bell this round ({self.shown_bell} of {SHOWN_BELLS}).")
        else:
            if again:
                self.log.append(f"{source}. The bell tolls again, {self.shown_bell} of {SHOWN_BELLS}.")
            else:
                self.log.append(f"{source}: the bell tolls, {self.shown_bell} of {SHOWN_BELLS}.")
        if self.doom_bell >= self.auto_gate_bell and not self.heart_gate_open:
            self.heart_gate_open = True
            self.drake_schedule_bonus = 1
            self.log.append(f"The {ORDINALS[self.shown_gate_bell]} bell: the Three Keyholes swing open, and {self.words['guardian_short']} grows harder to beat (DC +1).")
        if self.doom_bell >= self.max_bells:
            self._resolve_twelfth_bell()

    def _end_full_round(self) -> None:
        # Cycle oldest Market Row card into market_discard if nobody bought this round so row stays fresh
        if self.market_row and len(self.market_deck) > 0 and self.round_num % 2 == 0:
            self.market_discard.append(self.market_row.pop(0))
            self._refill_market()
        self.round_num += 1
        # Visible Bell Schedule (Muse Fix #3): Bell starts on descent OR automatically starting at Round 5
        if self.bells_active:
            self._tick_doom_bell(f"End of Round {self.round_num - 1}")
        elif self.story_entered_round is not None and self.round_num - self.story_entered_round >= 2:
            self._tick_doom_bell(f"A round after the first boots in {self.place_name('middle')}")
        elif self.round_num > self.first_bell_schedule_round:
            self._tick_doom_bell(f"End of Round {self.round_num - 1}, the bell keeps its own hour")

    def _resolve_twelfth_bell(self) -> None:
        quiet = self.any_quiet_ending_ready()
        if quiet is not None:
            q_txt = self.pack.get("guardian", {}).get("quiet_ending_text") or "Quiet Ending at Bell 12: returned the Pledge Ring and silenced the bell"
            self._record_victory(quiet, reason=f"Quiet Ending at the twelfth bell: {q_txt}")
            return
        if self.mode == "coop":
            self.finished = True
            self.phase = "over"
            self.winner_summary = {
                "won": False,
                "mode": "coop",
                "winner_name": self.words["guardian_short"],
                "reason": self.words["loss_reason"],
            }
            self._award_chronicle_xp(won=False, winner_seat=None)
            self.log.append(self.words["twelfth_bell_log"])
        else:
            best = max(self.heroes, key=lambda h: (h.trophies, h.bell_tokens, h.coin, -h.seat))
            self._record_victory(best, reason=f"Lesser Victory on Trophies ({best.trophies}) at the Twelfth Bell")

    def _record_victory(self, hero: Hero, reason: str) -> None:
        self.finished = True
        self.phase = "over"
        self.winner_summary = {
            "won": True,
            "mode": self.mode,
            "winner_seat": hero.seat,
            "winner_name": "The Company" if self.mode == "coop" else hero.name,
            "lead_hero": hero.name,
            "reason": reason,
        }
        self._award_chronicle_xp(won=True, winner_seat=hero.seat)
        self.log.append(f"Victory for {self.winner_summary['winner_name']}: {reason}.")

    def _award_chronicle_xp(self, won: bool, winner_seat: int | None) -> None:
        trait_defs = self.classes_doc["chronicle_traits"]
        heroes_db = self.chronicle.setdefault("heroes", {})
        for h in self.heroes:
            gain = (3 if won else 1) + (1 if h.seat == winner_seat else 0) + (h.trophies // 4)
            h.chronicle_xp += gain
            rec = heroes_db.setdefault(h.name, {"xp": 0, "traits": []})
            rec["xp"] = h.chronicle_xp
            rec["traits"] = list(h.chronicle_traits)
            for td in trait_defs:
                if td["id"] not in rec["traits"] and rec["xp"] >= int(td["xp_cost"]):
                    rec["xp"] -= int(td["xp_cost"])
                    rec["traits"].append(td["id"])
                    h.chronicle_xp = rec["xp"]
                    h.chronicle_traits = list(rec["traits"])
                    break
        try:
            save_chronicle(self.chronicle_path, self.chronicle)
        except OSError:
            pass

    # ------------------------------------------------------------------ Bot AI (Single-Motion Turn)
    def play_ai_turn(self) -> dict:
        hero = self.current_hero
        start_ring, start_space = hero.ring, hero.space
        if self.phase == "spin" and self.can_stand_ground() and self._ai_should_stand(hero):
            self.stand_ground()
        if self.phase == "spin":
            self.spin_wheel()
        if self.phase == "move" and self.legal_moves:
            pick = self._ai_choose_move(hero, self.legal_moves)
            self.move_to_space(pick["ring"], pick["space"])
        if self.phase == "encounter" and self.active_encounter:
            self._ai_resolve_encounter(hero)
        if self.phase == "market" and not self.finished:
            self._ai_shop_market(hero)
            self.end_turn()
        return {
            "seat": hero.seat,
            "name": hero.name,
            "from": (start_ring, start_space),
            "to": (hero.ring, hero.space),
        }

    def _ai_should_stand(self, hero: Hero) -> bool:
        sp = self.space_info(hero.ring, hero.space)
        try:
            cost = int((self.encounter_by_id(sp["enc_id"]).get("hazard") or {}).get("hp", 1))
        except Exception:
            cost = 1
        if sp.get("kind") == "boss":
            return hero.hp - cost >= 1
        return hero.hp - cost > 2

    def _ai_choose_move(self, hero: Hero, moves: list[dict]) -> dict:
        for m in moves:
            if m["kind"] == "boss":
                return m
        if hero.ring == "inner":
            return min(moves, key=lambda m: min((m["space"] - 3) % 6, (3 - m["space"]) % 6))
        if hero.ring == "outer" and (hero.coin >= 2 or hero.trophies >= 2):
            for m in moves:
                if m["ring"] == "middle" or m["kind"] == "gate":
                    return m
            return min(moves, key=lambda m: min((m["space"] - 8) % 16, (8 - m["space"]) % 16))
        if hero.ring == "middle" and (self.heart_gate_open or hero.bell_tokens >= 2 or hero.trophies >= 3):
            for m in moves:
                if m["ring"] == "inner" or m["kind"] == "gate":
                    return m
            return min(moves, key=lambda m: min((m["space"] - 6) % 12, (6 - m["space"]) % 12))
        for m in moves:
            if m["kind"] == "patron" and hero.coin >= 2:
                sp = self.space_info(m["ring"], m["space"])
                if sp.get("patron_id") not in hero.completed_patrons:
                    return m
        return moves[0]

    def _ai_resolve_encounter(self, hero: Hero) -> None:
        ae = self.active_encounter
        if not ae:
            return
        if ae["kind"] == "gate":
            lack = 0
            if ae.get("target_ring") == "inner" and not self.heart_gate_open:
                lack = max(0, int(getattr(self, "gate_tokens", 3)) - hero.bell_tokens)
            if not (lack and hero.hp - lack <= 2):      # Gamerz 19:08: never force the Keyholes down to 2 HP or less
                try:
                    self.pay_gate_or_patron()
                    return
                except ValueError:
                    pass

        guard = 0
        while self.phase == "encounter" and ae and not ae["resolved"] and guard < 16:
            guard += 1
            needed = self.next_needed_symbol()
            if needed is None:
                break
            idx = next((i for i, c in enumerate(hero.hand) if self.card_matches_symbol(c, needed)), None)
            if idx is not None:
                use_pyre = hero.subclass_id == "pyre_weaver" and len(hero.hand) >= 3
                self.play_track_card(hero.seat, idx, pyre_double=use_pyre)
                continue
            # Co-op AI allies pitch matching cards (any matching card in same ring if holding > 2 cards, or assist card)
            assisted = False
            if self.mode == "coop":
                for ally in self.heroes:
                    if ally.seat == hero.seat or ally.human:
                        continue
                    a_idx = next(
                        (
                            i for i, c in enumerate(ally.hand)
                            if self.can_card_be_played_by_seat(ally.seat, c, needed)[0]
                        ),
                        None,
                    )
                    if a_idx is not None and len(ally.hand) > 2:
                        self.play_track_card(ally.seat, a_idx)
                        assisted = True
                        break
            if assisted:
                continue
            # Pitch an off-symbol card for +3 on Boss or high-DC fights when holding spare cards
            if len(hero.hand) >= 3 and ae["dc"] - hero.mods.get(ae["stat"], 0) >= 12 and ae.get("boost_bonus", 0) == 0:
                self.boost_d20_with_card(hero.seat, 0, mode="plus3")
            self.roll_d20_gambit()

        if self.phase == "encounter" and ae and not ae["resolved"] and ae["kind"] == "patron":
            try:
                self.pay_gate_or_patron()
            except ValueError:
                ae["resolved"] = True
                self.phase = "market"

    def _ai_shop_market(self, hero: Hero) -> None:
        best_i, best_score = None, -1
        for i, card in enumerate(self.market_row):
            cost, ban = self.market_card_cost(hero, card, to_top=False)
            if ban or cost > hero.coin:
                continue
            if hero.ring == "outer" and "middle" not in hero.unlocked_rings and hero.coin - cost < 2:
                continue
            score = len(card.get("symbols", ())) * 2 + (1 if card.get("assist") and self.mode == "coop" else 0)
            if score > best_score:
                best_i, best_score = i, score
        if best_i is not None:
            self.buy_market_card(best_i, to_top=False)

    # ------------------------------------------------------------------ Save / Load Serialization
    def to_dict(self) -> dict:
        return {
            "version": VERSION,
            "seed": self.seed,
            "adventure": self.adventure,
            "mode": self.mode,
            "difficulty": self.difficulty,
            "own_dice": bool(getattr(self, "own_dice", False)),
            "rng_state": json.loads(json.dumps(self.rng.getstate(), default=list)),
            "heroes": [h.to_dict() for h in self.heroes],
            "market_deck": copy.deepcopy(self.market_deck),
            "market_discard": copy.deepcopy(self.market_discard),
            "market_row": copy.deepcopy(self.market_row),
            "round_num": self.round_num,
            "turn_seat": self.turn_seat,
            "doom_bell": self.doom_bell,
            "max_bells": self.max_bells,
            "auto_gate_bell": self.auto_gate_bell,
            "first_bell_schedule_round": self.first_bell_schedule_round,
            "rules_rev": int(getattr(self, "rules_rev", 1)),
            "gate_tokens": int(getattr(self, "gate_tokens", 3)),
            "story_entered_round": getattr(self, "story_entered_round", None),
            "bells_active": self.bells_active,
            "heart_gate_open": self.heart_gate_open,
            "drake_schedule_bonus": self.drake_schedule_bonus,
            "space_visits": copy.deepcopy(self.space_visits),
            "phase": self.phase,
            "last_spin": copy.deepcopy(self.last_spin),
            "legal_moves": copy.deepcopy(self.legal_moves),
            "active_encounter": copy.deepcopy(self.active_encounter),
            "last_d20": copy.deepcopy(self.last_d20),
            "market_bought_turn": self.market_bought_turn,
            "reverse_step_used": self.reverse_step_used,
            "finished": self.finished,
            "winner_summary": copy.deepcopy(self.winner_summary),
            "log": list(self.log[-80:]),
        }

    @classmethod
    def from_dict(cls, doc: dict, data_dir: str | None = None, chronicle_path: str | None = None) -> "SsgmsGame":
        g = cls.__new__(cls)
        g.data_dir = data_dir or DATA_DIR
        g.classes_doc = load_json_data("ssgms_classes_v1.json", g.data_dir)
        g.market_doc = load_json_data("ssgms_market_v1.json", g.data_dir)
        g.adventure = adventure_id(doc.get("adventure"))      # a save from before 0.2.0's second adventure has none
        g.pack = load_adventure_pack(g.adventure, g.data_dir)
        g.words = adventure_words(g.pack)
        g.seed = str(doc["seed"])
        g.rng = random.Random(g.seed)
        st = doc.get("rng_state")
        if st and isinstance(st, list) and len(st) == 3:
            g.rng.setstate((st[0], tuple(st[1]), st[2]))
        g.mode = doc["mode"]
        g.difficulty = doc["difficulty"]
        g.own_dice = bool(doc.get("own_dice", False))
        g.chronicle_path = chronicle_path or os.path.join(BASE_DIR, "saves", "chronicle_v1.json")
        g.chronicle = load_chronicle(g.chronicle_path)
        g.heroes = [Hero.from_dict(x) for x in doc["heroes"]]
        g.market_deck = copy.deepcopy(doc["market_deck"])
        g.market_discard = copy.deepcopy(doc.get("market_discard") or [])
        g.market_row = copy.deepcopy(doc["market_row"])
        g.round_num = int(doc["round_num"])
        g.turn_seat = int(doc["turn_seat"])
        g.doom_bell = int(doc["doom_bell"])
        g.max_bells = int(doc.get("max_bells", 12))
        g.auto_gate_bell = int(doc.get("auto_gate_bell", 6))
        g.first_bell_schedule_round = int(doc.get("first_bell_schedule_round", 5))
        # A save from before 0.2.0 has no rules_rev: it plays on under the rules it was started with.
        g.rules_rev = int(doc.get("rules_rev", 1))
        g.gate_tokens = int(doc.get("gate_tokens", 3))
        ser = doc.get("story_entered_round")
        g.story_entered_round = int(ser) if isinstance(ser, int) and not isinstance(ser, bool) else None
        g.bells_active = bool(doc["bells_active"])
        g.heart_gate_open = bool(doc["heart_gate_open"])
        g.drake_schedule_bonus = int(doc.get("drake_schedule_bonus", 0))
        g.space_visits = copy.deepcopy(doc.get("space_visits") or {})
        g.phase = doc["phase"]
        g.last_spin = copy.deepcopy(doc.get("last_spin"))
        g.legal_moves = copy.deepcopy(doc.get("legal_moves") or [])
        g.active_encounter = copy.deepcopy(doc.get("active_encounter"))
        g.last_d20 = copy.deepcopy(doc.get("last_d20"))
        g.market_bought_turn = bool(doc.get("market_bought_turn", False))
        g.reverse_step_used = bool(doc.get("reverse_step_used", False))
        g.finished = bool(doc.get("finished", False))
        g.winner_summary = copy.deepcopy(doc.get("winner_summary"))
        g.log = list(doc.get("log") or [])
        return g

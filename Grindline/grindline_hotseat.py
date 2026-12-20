#!/usr/bin/env python3
"""GRINDLINE 0.7.1 Hot-Seat Multiplayer Module (P1_GEM-153 — Coro).

Implements the complete 1-4 human "pass the mouse" hot-seat state machine:
- Welcome setup: "How many players at this computer?" (1-4), name + color per human, optional AI fill
- Internal dice lock whenever 2+ humans play (own-dice dimmed with exact GEM-153 reason)
- Full-screen no-peek handoff curtain ("Pass the mouse to <Name>" + "I'm ready")
- Multi-seat save/load resuming directly on the active player's handoff screen
- Standings table rows with human markers + Winner screen with Herald headline & "Play again with the same people"
- Zero impact on single-player (--legacy-061 / 0.6.2 / 0.6.3 parity untouched)
"""
from __future__ import annotations

import copy
import json
import random
import grindline_board as _GB  # 0.7.5 board: size and road order come from grindline_squares.json

PLAYER_COLORS = (
    {"id": "gold", "name": "Gold", "hex": "#F5C438"},
    {"id": "rose", "name": "Rose", "hex": "#F43F5E"},
    {"id": "violet", "name": "Violet", "hex": "#A855F7"},
    {"id": "emerald", "name": "Emerald", "hex": "#10B981"},
)

DEFAULT_AI_RIVALS = (
    {"name": "Tanner Vance", "archetype": "grinder", "path": "corporate", "color": "rose"},
    {"name": "Sloane Mercer", "archetype": "clout_shark", "path": "tech", "color": "violet"},
    {"name": "Devon Cho", "archetype": "investor", "path": "finance", "color": "emerald"},
)

WELCOME_PLAYERS_PROMPT = "How many players at this computer?"
DICE_LOCK_REASON = "Multiplayer games use the game's dice"


def build_welcome_players_menu(default_multiplayer: bool = False) -> dict:
    """Return structured welcome menu for choosing 1-4 local players."""
    return {
        "id": "welcome_players",
        "title": WELCOME_PLAYERS_PROMPT,
        "subtitle": "Pass the mouse around one PC (1-4 players). Empty seats can be filled by AI rivals.",
        "default_players": 2 if default_multiplayer else 1,
        "options": [
            {"key": "1", "players": 1, "label": "1 Player (Solo vs 3 AI Rivals)", "disabled": False},
            {"key": "2", "players": 2, "label": "2 Players (Hot-Seat)", "disabled": False},
            {"key": "3", "players": 3, "label": "3 Players (Hot-Seat)", "disabled": False},
            {"key": "4", "players": 4, "label": "4 Players (Full Table)", "disabled": False},
        ],
    }


def build_dice_options(human_count: int) -> list[dict]:
    """Return welcome dice choices; dims 'Roll my own dice' for 2+ humans."""
    mp = int(human_count) >= 2
    return [
        {
            "key": "system",
            "label": "The game rolls the dice",
            "disabled": False,
            "disabled_reason": None,
        },
        {
            "key": "own",
            "label": "Roll my own dice",
            "disabled": mp,
            "disabled_reason": DICE_LOCK_REASON if mp else None,
        },
    ]


class HotSeatSession:
    """Deterministic 1-4 human + optional AI hot-seat controller for GRINDLINE 0.7.1."""

    def __init__(
        self,
        humans: list[dict],
        fill_ai: bool = True,
        difficulty: str = "thick",
        dice_mode: str = "system",
        seed: int = 1,
        max_weeks: int = 24,
    ):
        if not (1 <= len(humans) <= 4):
            raise ValueError("human_count must be between 1 and 4")
        self.difficulty = difficulty
        self.human_count = len(humans)
        # GEM-153 §2: 2+ humans always lock to internal dice roller
        self.dice_mode = "system" if self.human_count >= 2 else (dice_mode or "system")
        self.seed = int(seed)
        self.max_weeks = int(max_weeks)
        self.rng = random.Random(self.seed * 313 + 7)
        self.week = 1
        self.finished = False
        self.winner_idx = None

        used_colors = set()
        self.seats: list[dict] = []
        for idx, h in enumerate(humans):
            col = h.get("color") or PLAYER_COLORS[idx % 4]["id"]
            if col in used_colors:
                for c in PLAYER_COLORS:
                    if c["id"] not in used_colors:
                        col = c["id"]
                        break
            used_colors.add(col)
            self.seats.append({
                "seat_idx": idx,
                "name": str(h.get("name") or f"Player {idx + 1}").strip(),
                "human": True,
                "color": col,
                "path": h.get("path", "corporate"),
                "tier": 1,
                "cash": 350,
                "bankroll": 10,
                "clout": 4,
                "cred": 0,
                "joy": 50,
                "pos": 0,
                "hours_left": 40,
                "hand": [f"shift_{idx+1}_a", f"study_{idx+1}_b", f"rest_{idx+1}_c"],
                "herald_line": "",
            })

        if fill_ai and len(self.seats) < 4:
            for ai in DEFAULT_AI_RIVALS:
                if len(self.seats) >= 4:
                    break
                col = ai["color"]
                if col in used_colors:
                    for c in PLAYER_COLORS:
                        if c["id"] not in used_colors:
                            col = c["id"]
                            break
                used_colors.add(col)
                idx = len(self.seats)
                self.seats.append({
                    "seat_idx": idx,
                    "name": ai["name"],
                    "human": False,
                    "color": col,
                    "path": ai["path"],
                    "tier": 1,
                    "cash": 350,
                    "bankroll": 10,
                    "clout": 4,
                    "cred": 0,
                    "joy": 50,
                    "pos": 0,
                    "hours_left": 40,
                    "hand": [f"ai_shift_{idx}", f"ai_study_{idx}"],
                    "herald_line": "",
                })

        self.active_idx = 0
        self.handoff_active = self.human_count >= 2

    @property
    def active_seat(self) -> dict:
        return self.seats[self.active_idx]

    def visible_hand(self) -> list[str]:
        """Strict no-peek rule (GEM-153 §3): never expose cards on handoff screen or AI turns."""
        if self.handoff_active or self.finished:
            return []
        if not self.active_seat["human"]:
            return []
        return list(self.active_seat["hand"])

    def handoff_card(self) -> dict | None:
        if not self.handoff_active or self.finished:
            return None
        s = self.active_seat
        return {
            "seat_idx": s["seat_idx"],
            "name": s["name"],
            "color": s["color"],
            "prompt": f"Pass the mouse to {s['name']}",
            "button": "I'm ready",
            "hand_hidden": True,
        }

    def confirm_ready(self) -> bool:
        if self.handoff_active:
            self.handoff_active = False
            return True
        return False

    def play_turn_step(self, card_idx: int = 0) -> dict:
        if self.handoff_active:
            raise RuntimeError("Cannot play card while handoff curtain is active")
        s = self.active_seat
        roll = self.rng.randint(1, 6)
        s["pos"] = _GB.BOARD.step(s["pos"], roll)
        pay = 120 + 25 * s["tier"] + self.rng.randint(0, 40)
        s["cash"] += pay
        s["hours_left"] = max(0, s["hours_left"] - 8)
        s["clout"] = min(100, s["clout"] + self.rng.randint(1, 4))
        s["cred"] = min(100, s["cred"] + self.rng.randint(1, 3))
        s["bankroll"] = min(100, int(s["cash"] // 130))
        if s["cred"] >= s["tier"] * 12 and s["tier"] < 6:
            s["tier"] += 1
        return {"seat": s["name"], "roll": roll, "pos": s["pos"], "cash": s["cash"], "tier": s["tier"]}

    def end_turn(self) -> dict:
        self.active_idx += 1
        if self.active_idx >= len(self.seats):
            self.active_idx = 0
            self.week += 1
            for s in self.seats:
                s["hours_left"] = 40
            if self.week > self.max_weeks:
                self._finish_season()
                return {"event": "season_over", "winner": self.seats[self.winner_idx]["name"]}
        if self.active_seat["human"] and self.human_count >= 2:
            self.handoff_active = True
            return {"event": "handoff", "next": self.active_seat["name"]}
        self.handoff_active = False
        return {"event": "next_turn", "next": self.active_seat["name"], "human": self.active_seat["human"]}

    def _finish_season(self):
        self.finished = True
        self.handoff_active = False
        scored = sorted(
            self.seats,
            key=lambda s: (s["tier"], s["bankroll"] + s["clout"] + s["cred"] + s["joy"], s["cash"]),
            reverse=True,
        )
        self.winner_idx = scored[0]["seat_idx"]
        for s in self.seats:
            if s["seat_idx"] == self.winner_idx:
                s["herald_line"] = f"{s['name']} took the top floor in Crosstown with ${s['cash']:,}."
            else:
                s["herald_line"] = f"{s['name']} closed the season at Tier {s['tier']} with ${s['cash']:,}."

    def standings_rows(self) -> list[dict]:
        return [
            {
                "seat_idx": s["seat_idx"],
                "seat": s["name"],
                "human": s["human"],
                "color": s["color"],
                "tier": s["tier"],
                "bankroll": s["bankroll"],
                "clout": s["clout"],
                "cred": s["cred"],
                "joy": s["joy"],
                "cash": s["cash"],
                "cash_fmt": f"${s['cash']:,}",
            }
            for s in self.seats
        ]

    def winner_screen(self) -> dict | None:
        if not self.finished:
            return None
        return {
            "winner": self.seats[self.winner_idx]["name"],
            "table": self.standings_rows(),
            "headlines": [(s["name"], s["herald_line"]) for s in self.seats],
            "play_again_button": "Play again with the same people",
        }

    def play_again_same_people(self, new_seed: int | None = None) -> "HotSeatSession":
        humans = [{"name": s["name"], "color": s["color"], "path": s["path"]} for s in self.seats if s["human"]]
        has_ai = any(not s["human"] for s in self.seats)
        return HotSeatSession(
            humans=humans,
            fill_ai=has_ai,
            difficulty=self.difficulty,
            dice_mode=self.dice_mode,
            seed=(self.seed + 1) if new_seed is None else new_seed,
            max_weeks=self.max_weeks,
        )

    def to_save_dict(self) -> dict:
        return {
            "version": "0.7.1",
            "difficulty": self.difficulty,
            "dice_mode": self.dice_mode,
            "seed": self.seed,
            "max_weeks": self.max_weeks,
            "week": self.week,
            "active_idx": self.active_idx,
            "human_count": self.human_count,
            "finished": self.finished,
            "winner_idx": self.winner_idx,
            "seats": copy.deepcopy(self.seats),
        }

    @classmethod
    def from_save_dict(cls, obj: dict) -> "HotSeatSession":
        humans = [s for s in obj["seats"] if s.get("human")]
        has_ai = any(not s.get("human") for s in obj["seats"])
        sess = cls(
            humans=humans,
            fill_ai=has_ai,
            difficulty=obj.get("difficulty", "thick"),
            dice_mode=obj.get("dice_mode", "system"),
            seed=obj.get("seed", 1),
            max_weeks=obj.get("max_weeks", 24),
        )
        sess.week = int(obj["week"])
        sess.active_idx = int(obj["active_idx"])
        sess.finished = bool(obj.get("finished", False))
        sess.winner_idx = obj.get("winner_idx")
        sess.seats = copy.deepcopy(obj["seats"])
        sess.handoff_active = (not sess.finished) and (sess.human_count >= 2) and sess.active_seat["human"]
        return sess


def prompt_cli_hotseat_setup(diff: str, seed: int, default_players: int | None = None,
                             default_multiplayer: bool = False, say=print, ask=input):
    """Interactive CLI welcome flow: 'How many players at this computer?' (1-4), name+color, AI fill, dice rule."""
    if default_players is not None:
        n_players = max(1, min(4, int(default_players)))
    else:
        prompt = f"{WELCOME_PLAYERS_PROMPT} (1-4, default {'2' if default_multiplayer else '1'}): "
        raw = str(ask(prompt) or "").strip()
        if raw in ("1", "2", "3", "4"):
            n_players = int(raw)
        else:
            n_players = 2 if default_multiplayer else 1
    if n_players <= 1:
        return None
    color_ids = [c["id"] for c in PLAYER_COLORS]
    used = set()
    humans = []
    for i in range(n_players):
        default_name = f"Player {i + 1}"
        nm = str(ask(f"  Player {i + 1} name (default {default_name}): ") or "").strip() or default_name
        avail = [c for c in PLAYER_COLORS if c["id"] not in used]
        opts = ", ".join(f"{k + 1}={c['name']}" for k, c in enumerate(avail))
        col_raw = str(ask(f"  {nm}'s color ({opts}, default {avail[0]['name']}): ") or "").strip().lower()
        chosen = avail[0]["id"]
        if col_raw.isdigit() and 1 <= int(col_raw) <= len(avail):
            chosen = avail[int(col_raw) - 1]["id"]
        elif col_raw in [c["id"] for c in avail]:
            chosen = col_raw
        used.add(chosen)
        humans.append({"name": nm, "color": chosen, "path": "corporate"})
    fill_ai = True
    if n_players < 4:
        ai_raw = str(ask("  Fill empty seats with AI rivals? (y/n, default y): ") or "y").strip().lower()
        fill_ai = not ai_raw.startswith("n")
    say(f"  Dice: The game rolls the dice. (Roll my own dice unavailable: {DICE_LOCK_REASON})")
    return HotSeatSession(humans=humans, fill_ai=fill_ai, difficulty=diff, dice_mode="system", seed=seed)

"""GRINDLINE 85 Base Action & Interaction Cards Engine (0.9.3 Step 2 v2, Codez Annex).

Data-driven resolver for all 85 base expansion cards in `data/grindline_85_base_cards.json`
using 5 reusable JSON hook fields (zero unwired tags, exact live Crosstown square names):
  1. `requires_prev_tag`  -- Chain & Combo play-order trigger
  2. `bonus_square_id`    -- Live Crosstown board space name trigger (pipe-delimited)
  3. `rival_action`       -- Live rival state trigger (present, trailing, same square, clout lead)
  4. `asset_scale`        -- Live player asset/meter scale (properties, passive, clout, cash, cred, joy)
  5. `boss_week_tag`      -- Boss Week / late-season trigger
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DEFAULT_CARDS_JSON = Path(__file__).resolve().parent / "data" / "grindline_85_base_cards.json"

FAMILY_FRAME_COLORS: dict[str, str] = {
    "Chain": "#2E6F9E",
    "Board": "#3B7A57",
    "Rival": "#9E3B33",
    "People": "#C47D2B",
    "Assets": "#6B4E8A",
    "Crisis": "#8F4A24",
    "Legacy": "#B8943E",
}


def load_85_cards(path: str | Path | None = None) -> dict[str, Any]:
    """Load and return the 85-card JSON catalog."""
    p = Path(path) if path is not None else DEFAULT_CARDS_JSON
    return json.loads(p.read_text(encoding="utf-8"))


def get_unlocked_pool(cards: list[dict[str, Any]], current_act: int) -> list[dict[str, Any]]:
    """Return Act-tiered shop/draft pool (no Act 4 / Legacy cards before Act 4)."""
    act = max(1, min(4, int(current_act)))
    return [c for c in cards if int(c.get("act", c.get("unlock_act", 1))) <= act]


def get_card_frame_color(card: dict[str, Any]) -> str:
    """Return family-colored placeholder frame hex."""
    fam = str(card.get("family", ""))
    return str(card.get("frame_color") or FAMILY_FRAME_COLORS.get(fam, "#4A5568"))


def _norm_sq(name: str) -> str:
    return " ".join(str(name or "").strip().lower().split())


def resolve_card_hooks(card: dict[str, Any], ctx: dict[str, Any]) -> dict[str, Any]:
    """Resolve a card through the 5 reusable JSON hooks against live runtime context `ctx`."""
    triggered: list[str] = []
    scale_value = 0

    req_tag = card.get("requires_prev_tag")
    if req_tag:
        prev_tags = set(ctx.get("prev_tags") or [])
        if req_tag in prev_tags:
            triggered.append(f"requires_prev_tag:{req_tag}")

    bonus_sq = card.get("bonus_square_id")
    if bonus_sq:
        cur_name = _norm_sq(ctx.get("current_square_name") or ctx.get("current_square_id") or "")
        owned_n = int((ctx.get("owned_counts") or {}).get("owned_properties", 0))
        if bonus_sq == "any_square":
            triggered.append("bonus_square_id:any_square")
        elif bonus_sq == "owned_property_square":
            if owned_n > 0:
                triggered.append("bonus_square_id:owned_property_square")
        elif cur_name:
            targets = {_norm_sq(part) for part in str(bonus_sq).split("|") if part.strip()}
            if cur_name in targets:
                triggered.append(f"bonus_square_id:{bonus_sq}")

    rival_act = card.get("rival_action")
    if rival_act:
        rflags = set(ctx.get("rival_flags") or [])
        if ctx.get("rival_present"):
            rflags.add("rival_present")
        if rival_act in rflags:
            triggered.append(f"rival_action:{rival_act}")

    asset_key = card.get("asset_scale")
    if asset_key:
        owned = ctx.get("owned_counts") or {}
        qty = int(owned.get(asset_key, 0))
        if qty > 0:
            scale_value = qty
            triggered.append(f"asset_scale:{asset_key}={qty}")

    boss_tag = card.get("boss_week_tag")
    if boss_tag:
        active_boss = str(ctx.get("active_boss_week") or "")
        week = int(ctx.get("week", 0))
        if boss_tag == "late_season":
            if week >= 13:
                triggered.append("boss_week_tag:late_season")
        elif active_boss and (boss_tag == "any_boss_week" or boss_tag == active_boss):
            triggered.append(f"boss_week_tag:{boss_tag}")

    return {
        "card_id": card.get("id"),
        "name": card.get("name"),
        "family": card.get("family"),
        "frame_color": get_card_frame_color(card),
        "triggered_hooks": triggered,
        "hook_count": len(triggered),
        "asset_scale_value": scale_value,
    }

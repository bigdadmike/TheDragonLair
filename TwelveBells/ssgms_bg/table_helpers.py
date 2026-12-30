"""Small helpers for the Twelve Bells table (0.2.0).

First written by Codez for 0.1.4 (GEM-800) as tools/three_rings_014_helpers.py and
reviewed by Oracle; moved here and called by the window in 0.2.0 (GEM-810, Duet).
  - the game's shown title and the three places' shown names
  - Oracle's measured centres for the painted board (1344x756, drawn 732 high)
  - the three zoom steps
  - the check on a typed d20
  - a save written whole or not at all, and a load that never crashes on a damaged file
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

GAME_TITLE = "Twelve Bells"

RING_DISPLAY_NAMES: dict[str, str] = {
    "outer": "the Road",
    "middle": "the Undercroft",
    "inner": "the Heart",
}

RING_LABELS_SHORT: dict[str, str] = {
    "outer": "The Road",
    "middle": "The Undercroft",
    "inner": "The Heart",
}

# Oracle's measure of board_three_rings_mat.png: (centre x, centre y, radius x, radius y, places)
# in the 1920x1080 canvas, with the board drawn in the rectangle (368, 100, 926, 732).
ORACLE_RING_CENTERS: dict[str, tuple[int, int, int, int, int]] = {
    "outer": (831, 466, 342, 324, 16),
    "middle": (831, 466, 240, 228, 12),
    "inner": (831, 466, 148, 142, 6),
}

# Crystal's round board of 2026-12-28 (GEM-810): a square mat, its rings true circles, no painted place circles.
# Measured by Duet on the 2048 picture and put in the same board units, with the mat 732 tall and centred on
# Oracle's centre. For Oracle and Dexter to check. The game draws the place discs itself on this board.
ROUND_RING_CENTERS: dict[str, tuple[int, int, int, int, int]] = {
    "outer": (831, 466, 311, 311, 16),
    "middle": (831, 466, 227, 227, 12),
    "inner": (831, 466, 130, 130, 6),
}
BOARD_LAYOUTS = {"classic": ORACLE_RING_CENTERS, "round": ROUND_RING_CENTERS}

ZOOM_SCALES: tuple[float, float, float] = (1.0, 1.65, 2.45)
ZOOM_LABELS: tuple[str, str, str] = ("Whole Board", "One Place", "Close Up")   # Shakespeare, 18:27 Dec 28: "One Ring" must go
DAMAGED_SAVE_MESSAGE = "That save could not be read."


def ring_display_name(ring_key: str, capitalized: bool = False) -> str:
    key = str(ring_key).strip().lower()
    if capitalized:
        return RING_LABELS_SHORT.get(key, ring_key)
    return RING_DISPLAY_NAMES.get(key, ring_key)


def ring_space_xy(ring_name: str, index: int, layout: str = "classic") -> tuple[int, int]:
    """Centre of a place on the board, in canvas pixels at the whole-board zoom step.
    layout "classic" is Oracle's measure of the first mat; "round" is the measure of Crystal's round board."""
    cx, cy, rx, ry, count = BOARD_LAYOUTS.get(layout, ORACLE_RING_CENTERS)[ring_name]
    ang = -math.pi / 2 + (2 * math.pi * (index % count)) / count
    if ring_name == "inner":
        ang += math.pi / 6  # the six panels sit between the bronze bars
    return (int(cx + rx * math.cos(ang)), int(cy + ry * math.sin(ang)))


def painted_mat_crop_rect(board_w: int, board_h: int) -> tuple[int, int, int]:
    """(scaled mat width, crop x, board height): the mat keeps its 1344x756 shape and is cut at the sides."""
    mw = int(round(1344 * board_h / 756))
    crop_x = max(0, (mw - board_w) // 2)
    return (mw, crop_x, board_h)


def zoom_window(board_x: float, board_y: float, board_w: float, board_h: float,
                focus_x: float, focus_y: float, zoom_step: int) -> tuple[float, float, float]:
    """(scale, left, top) of the part of the board that is shown, kept inside the board."""
    step = max(0, min(len(ZOOM_SCALES) - 1, int(zoom_step)))
    scale = ZOOM_SCALES[step]
    if step == 0:
        return (1.0, float(board_x), float(board_y))
    src_w, src_h = board_w / scale, board_h / scale
    left = max(float(board_x), min(float(board_x + board_w) - src_w, float(focus_x) - src_w / 2.0))
    top = max(float(board_y), min(float(board_y + board_h) - src_h, float(focus_y) - src_h / 2.0))
    return (scale, left, top)


def best_zoom_step_for_box(board_w: float, board_h: float, box_w: float, box_h: float, wanted_step: int) -> int:
    """The closest zoom step, no closer than wanted, that still shows a box of this size whole."""
    step = max(0, min(len(ZOOM_SCALES) - 1, int(wanted_step)))
    while step > 0 and (box_w > board_w / ZOOM_SCALES[step] or box_h > board_h / ZOOM_SCALES[step]):
        step -= 1
    return step


def validate_own_dice_roll(raw_value: Any) -> int | None:
    """A d20 a player typed or clicked: a whole number from 1 to 20, or None."""
    try:
        val = int(str(raw_value).strip())
    except (ValueError, TypeError):
        return None
    if 1 <= val <= 20:
        return val
    return None


def atomic_quick_save(payload: dict[str, Any], path: str | Path) -> Path:
    """Write the save to a side file, then swap it in: the save is whole or the old one stays."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target.with_name(f".{target.name}.tmp")
    text = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
    with open(tmp_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
        fh.flush()
        try:
            os.fsync(fh.fileno())
        except OSError:
            pass
    os.replace(tmp_path, target)
    return target


def safe_quick_load(path: str | Path) -> tuple[dict[str, Any] | None, str]:
    """Read a save; a missing, cut-off or damaged file gives (None, message), never an error."""
    target = Path(path)
    try:
        with open(target, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            return None, DAMAGED_SAVE_MESSAGE
        return data, ""
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return None, DAMAGED_SAVE_MESSAGE


def scrub_text_words(text: str) -> str:
    """Paralegal's and Shakespeare's two word changes for the adventure file."""
    out = text.replace("Bone-Carpet Barrow Wight", "Bone-Carpet Wight")
    out = out.replace("center vault", "centre")
    return out

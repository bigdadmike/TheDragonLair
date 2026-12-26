#!/usr/bin/env python3
"""Wire Crystal/Prism RADFALL: the Card Game art assets into an unpacked game folder (r2, Codez).

Changes in r2 (2026-12-24 20:14 PT, per Gamerz 20:09 PT ghost-ID alert & Clock 20:01 PT full-cards/ note):
  - Allowlists `rf_*` card art against `radfall/data/cards.json` (when present): unmapped/ghost IDs
    (such as `rf_site_021..037`) are skipped and reported in `skipped_unknown_ids` (never deleted;
    pass `--allow-unknown` to override).
  - Skips `full-cards/`, `archive/`, `_archive/`, and `archived/` subdirectories so Prism's framed
    cards or archived bonus art never overwrite raw card art in `art/cards/`.

Routes files from an art drop folder (e.g. Drops/Art/RADFALL/cardgame/):
  - `rf_battlefield_*.png` / `.jpg` -> `<game>/art/table/` (8 GEM-736 faction battlefields)
  - Valid `rf_*.png` / `.jpg` (card art) -> `<game>/art/cards/`
  - Inspects magic bytes and normalizes JPEG-in-`.png` extensions to `.jpg` cleanly.

Usage:
    python wire_radfall_art.py --art-dir /path/to/Drops/Art/RADFALL/cardgame --game-dir /path/to/RadfallCards --dry-run
    python wire_radfall_art.py --art-dir /path/to/Drops/Art/RADFALL/cardgame --game-dir /path/to/RadfallCards
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys

CARD_ID_RE = re.compile(r"^(rf_[a-z]+_\d{3})\.(png|jpg|jpeg)$", re.IGNORECASE)
BATTLEFIELD_RE = re.compile(r"^(rf_battlefield_[a-z]+)\.(png|jpg|jpeg)$", re.IGNORECASE)
SKIP_DIRS = {"full-cards", "full_cards", "archive", "_archive", "archived", "bonus", "__pycache__"}

EXPECTED_BATTLEFIELDS = (
    "rf_battlefield_sealed",
    "rf_battlefield_weirborn",
    "rf_battlefield_raiders",
    "rf_battlefield_collectors",
    "rf_battlefield_changed",
    "rf_battlefield_choir",
    "rf_battlefield_lens",
    "rf_battlefield_rusted",
)


def detect_real_ext(path: str) -> str:
    """Inspect magic bytes so JPEG-with-.png-extension files get their true extension."""
    with open(path, "rb") as fh:
        head = fh.read(12)
    if head.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    return os.path.splitext(path)[1].lower() or ".png"


def load_known_card_ids(game_root: str) -> set[str]:
    cards_json = os.path.join(game_root, "radfall", "data", "cards.json")
    if not os.path.isfile(cards_json):
        return set()
    with open(cards_json, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    cards_list = data if isinstance(data, list) else (data.get("cards") or [])
    return {str(c.get("id") or "").strip().lower() for c in cards_list if str(c.get("id") or "").strip()}


def wire_art(art_dir: str, game_dir: str, dry_run: bool = False, allow_unknown: bool = False) -> dict:
    art_root = os.path.abspath(art_dir)
    game_root = os.path.abspath(game_dir)
    cards_dst = os.path.join(game_root, "art", "cards")
    table_dst = os.path.join(game_root, "art", "table")

    known_ids = load_known_card_ids(game_root)

    if not dry_run:
        os.makedirs(cards_dst, exist_ok=True)
        os.makedirs(table_dst, exist_ok=True)

    copied_cards = []
    copied_battlefields = []
    normalized_ext = []
    skipped_unknown_ids = []

    for dirpath, dirnames, filenames in os.walk(art_root):
        dirnames[:] = [d for d in sorted(dirnames) if not d.startswith("_") and d.lower() not in SKIP_DIRS]
        for fn in sorted(filenames):
            src = os.path.join(dirpath, fn)
            m_bf = BATTLEFIELD_RE.match(fn)
            if m_bf:
                stem = m_bf.group(1).lower()
                real_ext = detect_real_ext(src)
                dst = os.path.join(table_dst, stem + real_ext)
                if real_ext != os.path.splitext(fn)[1].lower():
                    normalized_ext.append((fn, stem + real_ext))
                if not dry_run:
                    shutil.copy2(src, dst)
                copied_battlefields.append(stem + real_ext)
                continue

            m_card = CARD_ID_RE.match(fn)
            if m_card:
                stem = m_card.group(1).lower()
                if known_ids and not allow_unknown and stem not in known_ids:
                    skipped_unknown_ids.append(fn)
                    continue
                real_ext = detect_real_ext(src)
                dst = os.path.join(cards_dst, stem + real_ext)
                if real_ext != os.path.splitext(fn)[1].lower():
                    normalized_ext.append((fn, stem + real_ext))
                if not dry_run:
                    shutil.copy2(src, dst)
                copied_cards.append(stem + real_ext)

    missing_cards = []
    if known_ids:
        present_stems = set()
        if os.path.isdir(cards_dst):
            for fn in os.listdir(cards_dst):
                present_stems.add(os.path.splitext(fn)[0].lower())
        for fn in copied_cards:
            present_stems.add(os.path.splitext(fn)[0].lower())
        missing_cards = sorted(cid for cid in known_ids if cid not in present_stems)

    present_bfs = {os.path.splitext(x)[0].lower() for x in copied_battlefields}
    if os.path.isdir(table_dst):
        for fn in os.listdir(table_dst):
            present_bfs.add(os.path.splitext(fn)[0].lower())
    missing_bfs = [b for b in EXPECTED_BATTLEFIELDS if b not in present_bfs]

    return {
        "copied_cards": sorted(set(copied_cards)),
        "copied_battlefields": sorted(set(copied_battlefields)),
        "normalized_ext": normalized_ext,
        "skipped_unknown_ids": sorted(set(skipped_unknown_ids)),
        "missing_battlefields": missing_bfs,
        "total_cards_in_json": len(known_ids),
        "missing_cards_count": len(missing_cards),
        "missing_cards_sample": missing_cards[:20],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Wire RADFALL card art & GEM-736 battlefields (r2: allowlisted + skips full-cards/).")
    ap.add_argument("--art-dir", required=True, help="Path to Drops/Art/RADFALL/cardgame folder")
    ap.add_argument("--game-dir", required=True, help="Path to unpacked RadfallCards folder")
    ap.add_argument("--dry-run", action="store_true", help="Report what would be wired without copying")
    ap.add_argument("--allow-unknown", action="store_true", help="Copy rf_* files even if not in cards.json")
    args = ap.parse_args(argv)

    if not os.path.isdir(args.art_dir):
        print(f"[RADFALL-ART] ERROR: art-dir not found: {args.art_dir}", file=sys.stderr)
        return 2
    if not os.path.isdir(args.game_dir):
        print(f"[RADFALL-ART] ERROR: game-dir not found: {args.game_dir}", file=sys.stderr)
        return 2

    res = wire_art(args.art_dir, args.game_dir, dry_run=args.dry_run, allow_unknown=args.allow_unknown)
    mode = "DRY-RUN" if args.dry_run else "WIRED"
    print(
        f"[RADFALL-ART] {mode}: {len(res['copied_cards'])} card(s), "
        f"{len(res['copied_battlefields'])} battlefield(s), "
        f"{len(res['normalized_ext'])} ext-normalized (JPEG-in-PNG), "
        f"{len(res['skipped_unknown_ids'])} ghost/unknown ID(s) skipped, "
        f"missing battlefields={len(res['missing_battlefields'])}."
    )
    if res["skipped_unknown_ids"]:
        print(f"[RADFALL-ART] Skipped unmapped IDs: {', '.join(res['skipped_unknown_ids'][:10])}" + (" ..." if len(res["skipped_unknown_ids"]) > 10 else ""))
    if res["total_cards_in_json"]:
        have = res["total_cards_in_json"] - res["missing_cards_count"]
        print(f"[RADFALL-ART] Card coverage: {have}/{res['total_cards_in_json']} ({res['missing_cards_count']} missing).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Art allowlist validator, duplicate resolver & wiring helper for SSGMS Board Game v0.1.3 (P1_GEM-791 / P1_GEM-794, Codez).

Validates all 48 Wave 1 filenames from Section 5 of SSGMS-BOARDGAME_design-spec_GAMERZ_v1.1.md:
  - 12 Hero Standees (hero_bulwark.png .. hero_runesmith.png)
  - 20 Monster / Fight Standees (14 lampfall-1226 fights including boss_sten_quarry.png + 6 reusable archetypes)
  - 12 Encounter & Patron Standees (4 Patrons + 8 interactive encounters)
  - 4 Board & Stylized UI Assets (board_three_rings_mat.png, ui_brass_spinner_dial.png, ui_character_folio_frame.png, card_back_ssgms.png)

v0.1.3 Enhancements:
  - Skips `build_*`, `content_*`, `_Delete/`, `ARCHIVED_*`, and `SUPERSEDED_*` folders/files automatically.
  - Resolves duplicate Drive downloads (e.g. `enc_heart_hoard.png` vs `enc_heart_hoard (1).png`) by normalizing
    Drive ` (N)` suffixes to their canonical filename and selecting the candidate with the newest mtime (and largest size tie-breaker).
  - Normalizes JPEG-encoded `.png` drops into true lossless PNGs via Pillow while preserving RGBA transparency on standees.
  - Supports `--require-complete` to assert 48/48 painted assets are present and wired.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(HERE)

HERO_STANDEES_12 = (
    "hero_bulwark.png", "hero_breaker.png", "hero_cutpurse.png", "hero_lockbreaker.png",
    "hero_pyreweaver.png", "hero_riftcaller.png", "hero_oathkeeper.png", "hero_bellringer.png",
    "hero_pathfinder.png", "hero_bountyhunter.png", "hero_tinker.png", "hero_runesmith.png",
)

MONSTER_STANDEES_20 = (
    "mob_footpad.png", "mob_goblin_raider.png", "mob_levy_deserter.png", "mob_bugbear.png",
    "mob_giant_spider.png", "mob_outlaw_captain.png", "mob_ghoul.png", "mob_ogre.png",
    "mob_barrow_wight.png", "mob_troll.png", "mob_older_troll.png", "mob_vault_wight.png",
    "mob_bellshaft_harpy.png", "boss_sten_quarry.png", "mob_bandit_archer.png", "mob_crypt_stalker.png",
    "mob_mire_hound.png", "mob_stone_sentinel.png", "mob_cult_acolyte.png", "mob_iron_automaton.png",
)

ENCOUNTER_STANDEES_12 = (
    "patron_garrow.png", "patron_odo.png", "patron_lysa.png", "patron_yselle.png",
    "enc_hedge_witch.png", "enc_black_giant_inn.png", "enc_road_mill.png", "enc_deadfall_trap.png",
    "enc_steward_coffer.png", "enc_three_keyhole_gate.png", "enc_vault_mirror.png", "enc_heart_hoard.png",
)

UI_ASSETS_4 = (
    "board_three_rings_mat.png",
    "ui_brass_spinner_dial.png",
    "ui_character_folio_frame.png",
    "card_back_ssgms.png",
)

STANDEES_44 = HERO_STANDEES_12 + MONSTER_STANDEES_20 + ENCOUNTER_STANDEES_12
ALLOWLIST_48 = STANDEES_44 + UI_ASSETS_4

DRIVE_DUP_RE = re.compile(r"^(?P<stem>[a-z0-9_]+)\s*\(\d+\)(?P<ext>\.(?:png|jpg|jpeg))$", re.IGNORECASE)


def is_ignored_dir(name: str) -> bool:
    low = name.lower()
    return (
        name.startswith(("_", "ARCHIVED_", "ARCHIVED-", "SUPERSEDED_", "SUPERSEDED-", "."))
        or low.startswith(("build_", "content_", "__pycache__"))
    )


def is_ignored_file(name: str) -> bool:
    return name.startswith(("_", "ARCHIVED_", "ARCHIVED-", "SUPERSEDED_", "SUPERSEDED-", "."))


def canonical_candidate_name(filename: str) -> str:
    m = DRIVE_DUP_RE.match(filename)
    if m:
        return m.group("stem").lower() + ".png"
    stem, ext = os.path.splitext(filename)
    if ext.lower() in (".png", ".jpg", ".jpeg"):
        return stem + ".png"
    return filename


def detect_image_kind(path: str) -> str | None:
    try:
        with open(path, "rb") as fh:
            sig = fh.read(8)
    except OSError:
        return None
    if sig == b"\x89PNG\r\n\x1a\n":
        return "png"
    if sig[:3] == b"\xff\xd8\xff":
        return "jpeg"
    return None


def scan_source(src_dir: str) -> tuple[dict[str, str], int]:
    """Return ({canonical_name: chosen_path}, duplicate_collisions_resolved)."""
    found: dict[str, str] = {}
    dup_resolved = 0
    allow = set(ALLOWLIST_48)
    if not os.path.isdir(src_dir):
        return found, dup_resolved
    for root, dirs, files in os.walk(src_dir):
        dirs[:] = sorted(d for d in dirs if not is_ignored_dir(d))
        for fn in sorted(files):
            if is_ignored_file(fn):
                continue
            canon = canonical_candidate_name(fn)
            if canon not in allow:
                continue
            cand_p = os.path.join(root, fn)
            if canon not in found:
                found[canon] = cand_p
            else:
                dup_resolved += 1
                prev_p = found[canon]
                cand_key = (os.path.getmtime(cand_p), fn == canon, os.path.getsize(cand_p))
                prev_key = (os.path.getmtime(prev_p), os.path.basename(prev_p) == canon, os.path.getsize(prev_p))
                if cand_key >= prev_key:
                    found[canon] = cand_p
    return found, dup_resolved


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=os.path.join(BASE_DIR, "art"), help="Source folder containing painted PNGs")
    ap.add_argument("--target", default=os.path.join(BASE_DIR, "art"), help="Target game art/ folder")
    ap.add_argument("--dry-run", action="store_true", help="Validate allowlist and source coverage without copying")
    ap.add_argument("--require-complete", action="store_true", help="Exit non-zero unless all 48/48 allowlist assets are found")
    args = ap.parse_args(argv)

    assert len(ALLOWLIST_48) == 48 and len(set(ALLOWLIST_48)) == 48, "Allowlist must contain 48 unique filenames."
    pack_path = os.path.join(BASE_DIR, "data", "lampfall_1226_pack.json")
    with open(pack_path, "r", encoding="utf-8") as fh:
        pack = json.load(fh)
    assert set(pack["art_allowlist_48"]) == set(ALLOWLIST_48), "Pack allowlist mismatch."

    found, dup_resolved = scan_source(args.source)
    bad_headers = [fn for fn, p in found.items() if detect_image_kind(p) is None]
    if bad_headers:
        print(f"[ERROR] Invalid image headers detected: {bad_headers}", file=sys.stderr)
        return 1

    missing = sorted(set(ALLOWLIST_48) - set(found))
    if args.require_complete and missing:
        print(f"[ERROR] Missing {len(missing)}/48 required assets: {missing}", file=sys.stderr)
        return 1

    converted_jpegs = 0
    if not args.dry_run:
        st_dir = os.path.join(args.target, "standees")
        ui_dir = os.path.join(args.target, "ui")
        os.makedirs(st_dir, exist_ok=True)
        os.makedirs(ui_dir, exist_ok=True)
        for fn, src_p in sorted(found.items()):
            dst_p = os.path.join(ui_dir if fn in UI_ASSETS_4 else st_dir, fn)
            kind = detect_image_kind(src_p)
            if kind == "jpeg":
                from PIL import Image as _PilImage
                with _PilImage.open(src_p) as im:
                    im.load()
                    mode = "RGBA" if "A" in im.getbands() else "RGB"
                    im.convert(mode).save(dst_p, format="PNG", optimize=True)
                converted_jpegs += 1
            elif os.path.abspath(src_p) != os.path.abspath(dst_p):
                shutil.copyfile(src_p, dst_p)

    print(
        f"[wire_ssgms_art] allowlist=48/48 (standees=44, ui=4) | "
        f"painted_found={len(found)}/48 | dups_deduped={dup_resolved} | "
        f"normalized_jpeg={converted_jpegs} | dry_run={args.dry_run} | OK"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

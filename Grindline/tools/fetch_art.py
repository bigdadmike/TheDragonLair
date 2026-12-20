#!/usr/bin/env python3
"""GRINDLINE art fetcher (0.7.2). Copies the team's art into Grindline/art/ and makes every file a real PNG.

Install-Game.cmd runs this. It looks for the studio's art folders in this order:
  1. a folder given on the command line, or the GRINDLINE_ART_SRC environment variable
  2. a "Drops" folder above the game folder (the game sitting inside #SS on the Google Drive mirror)
  3. G:\\My Drive\\#SS and G:\\#SS (the Google Drive for desktop mirror)
It never overwrites a file the game already has. Files that are JPEG data under a .png name are converted,
and anything bigger than 1024 px on its long side is scaled down (the game never draws them larger).

Usage:  py -3 tools\\fetch_art.py [art_root] [--dest DIR] [--near DIR] [--force]
(--near also searches for a Drops folder above DIR: the installer passes the folder it was unzipped to.)
"""
from __future__ import annotations

import os
import sys

GAME_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_SIDE = 1024
MAX_SIDE_BY_DEST = {"char_creation": 512}  # tokens and gear are only drawn small

# source subfolder under Drops/Art/GRINDLINE  ->  destination under Grindline/art
ART_MAP = {
    "ui": "ui",
    "ui_redesign_v2": "ui_redesign_v2",
    "cards_base_v2": "cards_base_v2",
    "squares": os.path.join("board_kawaii", "squares"),
    "stickers": os.path.join("board_kawaii", "stickers"),
    "char_creation": "char_creation",
    "town": os.path.join("board_kawaii", "town"),      # 0.7.3: Prism's town backdrop + scene overlays (GEM-167)
    "jones_polish": "homes",                            # 0.7.6: Prism's home interiors for Move House (apt_tier*)
    "ui_077": "ui_077",                                 # 0.7.7: Prism's bubble button sprites (GEM-206), when they land
    "property": os.path.join("board_kawaii", "property"),  # 0.7.9: Prism's property art (GEM-180): signs, buildings, cards
    "exp_nightmarket": "exp_nightmarket", "standees": "standees",               # 0.7.9: Night Market stall pictures
    "herald": "herald",                                 # 0.7.10: Prism's newspaper page and reporter (GEM-226)
    "ui_0710": "ui_0710",                               # 0.7.12: Prism's Market button and category icons (GEM-220)
}
# 0.7.3: the town backdrop is drawn 128 world units wide, so it keeps its full 4096 px
MAX_SIDE_BY_PATH = {os.path.join("board_kawaii", "town"): 4096}
# Prism's runtime kit lives in Drops/GRINDLINE/ui_kit_v3 (only runtime_*.png ship; the numbered mockups are reference)
KIT_SUB = "ui_kit_v3"
SKIP_NAMES = {"grindline_ui_redesign_mockup_16x9.png"}


def candidate_roots(cli_root=None, near=None):
    """Yield (art_root, kit_root) pairs to try."""
    seen = set()
    out = []

    def add(art_root, kit_root):
        key = (os.path.abspath(art_root or ""), os.path.abspath(kit_root or ""))
        if key not in seen:
            seen.add(key)
            out.append((art_root, kit_root))

    for r in (cli_root, os.environ.get("GRINDLINE_ART_SRC")):
        if r:
            add(r, os.path.join(r, KIT_SUB) if os.path.isdir(os.path.join(r, KIT_SUB)) else
                os.path.join(r, "..", "..", "GRINDLINE", KIT_SUB))
    for start in (GAME_DIR, near):
        if not start:
            continue
        d = os.path.abspath(start)
        for _ in range(6):
            d = os.path.dirname(d)
            for drops in (os.path.join(d, "Drops"), os.path.join(d, "#SS", "Drops")):
                add(os.path.join(drops, "Art", "GRINDLINE"), os.path.join(drops, "GRINDLINE", KIT_SUB))
    for base in (r"G:\My Drive\#SS", r"G:\#SS", os.path.expanduser(r"~\My Drive\#SS")):
        add(os.path.join(base, "Drops", "Art", "GRINDLINE"), os.path.join(base, "Drops", "GRINDLINE", KIT_SUB))
    return out


def normalize_copy(src, dst, max_side=MAX_SIDE):
    """Copy src to dst as a real PNG no larger than max_side. Returns a short note."""
    from PIL import Image
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with Image.open(src) as im:
        fmt = im.format
        im.load()
        conv = im.convert("RGBA")
    big = max(conv.size) > max_side
    if big:
        conv.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    conv.save(dst, "PNG", optimize=True)
    notes = []
    if fmt != "PNG":
        notes.append(f"{fmt}->PNG")
    if big:
        notes.append(f"scaled to {conv.size[0]}x{conv.size[1]}")
    return ", ".join(notes)


def _bigger(src, dst):
    """0.7.9: the download ships play-size copies of the art; a full-size original on this PC replaces them."""
    try:
        from PIL import Image
        with Image.open(src) as a, Image.open(dst) as b:
            return max(a.size) > max(b.size) * 1.2 and max(b.size) < MAX_SIDE
    except Exception:
        return False


def fetch(art_root, kit_root, dest_art, force=False, verbose=True):
    copied, skipped, failed = 0, 0, []
    jobs = []
    if art_root and os.path.isdir(art_root):
        for sub, dsub in ART_MAP.items():
            sdir = os.path.join(art_root, sub)
            if not os.path.isdir(sdir):
                continue
            for fn in sorted(os.listdir(sdir)):
                if fn.lower().endswith(".png") and fn not in SKIP_NAMES and " (" not in fn:
                    jobs.append((os.path.join(sdir, fn), os.path.join(dest_art, dsub, fn)))
                elif sub == "town" and fn.lower().endswith(".json"):
                    jobs.append((os.path.join(sdir, fn), os.path.join(dest_art, dsub, fn)))
    if kit_root and os.path.isdir(kit_root):
        for fn in sorted(os.listdir(kit_root)):
            if fn.startswith("runtime_") and fn.lower().endswith(".png"):
                jobs.append((os.path.join(kit_root, fn), os.path.join(dest_art, KIT_SUB, fn)))
    for src, dst in jobs:
        if os.path.isfile(dst) and not force and not _bigger(src, dst):
            skipped += 1
            continue
        try:
            if dst.lower().endswith(".json"):
                import shutil
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(src, dst)
                copied += 1
                continue
            rel = os.path.relpath(dst, dest_art)
            sub_name = rel.split(os.sep)[0]
            mx = next((v for k, v in MAX_SIDE_BY_PATH.items() if rel.startswith(k + os.sep)), None)
            note = normalize_copy(src, dst, mx or MAX_SIDE_BY_DEST.get(sub_name, MAX_SIDE))
            copied += 1
            if verbose and note:
                print(f"  {os.path.relpath(dst, dest_art)}  ({note})")
        except Exception as exc:  # unreadable file: leave it, the game draws a fallback
            failed.append(f"{src}: {exc}")
    return copied, skipped, failed, len(jobs)


def main(argv):
    force = "--force" in argv
    dest = os.path.join(GAME_DIR, "art")
    if "--dest" in argv:
        dest = argv[argv.index("--dest") + 1]
    near = argv[argv.index("--near") + 1] if "--near" in argv else None
    pos = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in ("--dest", "--near"))]
    cli_root = pos[0] if pos else None
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("Art fetch skipped: Pillow is not installed yet (Install-Game.cmd installs it first).")
        return 0
    total_copied = 0
    found_any = False
    for art_root, kit_root in candidate_roots(cli_root, near):
        if not ((art_root and os.path.isdir(art_root)) or (kit_root and os.path.isdir(kit_root))):
            continue
        found_any = True
        print(f"Art source: {art_root}")
        c, s, f, n = fetch(art_root, kit_root, dest, force=force)
        total_copied += c
        print(f"  {c} copied, {s} already present, {len(f)} unreadable, {n} found")
        for line in f[:10]:
            print("  could not read:", line)
        break
    if not found_any:
        print("No studio art folder found next to the game or on G:. The game uses the art it ships with "
              "and draws the rest. To point at the art yourself: py -3 tools\\fetch_art.py \"<...>\\Drops\\Art\\GRINDLINE\"")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

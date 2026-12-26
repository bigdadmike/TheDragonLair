#!/usr/bin/env python3
"""GRINDLINE 0.7.15_r2 Studio Art, Design JSON & 10-Track Audio Fetcher (P0_GEM-339).

Fixes in 0.7.15_r2:
  - Returns non-zero (1) if Pillow (PIL) is missing or #SS/Drops/Art/GRINDLINE cannot be found,
    so Install-Game.cmd stops with a clear message instead of finishing silently with 175 pictures.
  - Prints the exact total PNG count in art/ at completion.
"""
from __future__ import annotations

import os
import shutil
import sys

GAME_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_SIDE = 1024
MAX_SIDE_BY_DEST = {"char_creation": 512}
MAX_SIDE_BY_PATH = {
    os.path.join("board_kawaii", "town"): 4096,
    "board_kawaii": 3440,
    "loading_screens": 1920,
    "loading": 1920,
}
KIT_SUB = "ui_kit_v3"
SKIP_NAMES = {"grindline_ui_redesign_mockup_16x9.png"}

ART_MAP = {
    "ui": "ui",
    "ui_redesign_v2": "ui_redesign_v2",
    "ui_chrome_v4": "ui_chrome_v4",
    "cards_banner_v3": "cards_banner_v3",
    "cards_base_v2": "cards_base_v2",
    "cards_role": "cards_base_v2",
    "cards_kawaii": "cards_kawaii",
    "squares": os.path.join("board_kawaii", "squares"),
    "stickers": os.path.join("board_kawaii", "stickers"),
    "tiles": os.path.join("board_kawaii", "tiles"),
    "buildings": os.path.join("board_kawaii", "buildings"),
    "ref": "board_kawaii",
    "char_creation": "char_creation",
    "town": os.path.join("board_kawaii", "town"),
    "jones_polish": "homes",
    "ui_076": "ui_076",
    "ui_077": "ui_077",
    "property": os.path.join("board_kawaii", "property"),
    "exp_nightmarket": "exp_nightmarket",
    "exp_seasons": "exp_seasons",
    "exp_council": "exp_council",
    "exp_coop": "exp_coop",
    "exp_rail": "exp_rail",
    "standees": "standees",
    "tokens": "tokens",
    "herald": "herald",
    "ui_0710": "ui_0710",
    "holiday_v1": "holiday",
    "074": "074",
    "ui_0714": "ui_0714",
    "ui_0715": "ui_0715",
    "loading_screens": "loading_screens",
    "loading": "loading",
}

CARD_ALIAS_GROUPS = [
    *[(f"med_r{i:02d}.png", f"hlth_r{i:02d}.png") for i in range(1, 11)],
    ("i_hr_cc.png", "i_hr.png", "r_hr_cc.png", "int_hr_cc.png"),
    ("i_reply_back.png", "i_bounce.png", "r_reply_back.png", "int_reply_back.png"),
    ("i_leak.png", "i_spreadsheet.png", "r_leak.png", "int_leak.png"),
    ("proj_tuneup_kit.png", "proj_tune_up_kit.png", "ks_tune_up_kit.png"),
    ("proj_fresh_basket.png", "ks_fresh_basket.png"),
    ("proj_press_clippings.png", "ks_press_clippings.png"),
    ("proj_festival_pass.png", "proj_harbor_lanterns.png", "ks_festival_pass.png"),
]

TEXT_AND_DESIGN_FILES = [
    (os.path.join("GRINDLINE", "text", "grindline_text_polish_0713_QUILL_v3.json"), "grindline_text_polish_0713_QUILL_v3.json"),
    (os.path.join("GRINDLINE", "text", "grindline_text_polish_0713_QUILL_v2.json"), "grindline_text_polish_0713_QUILL_v2.json"),
    (os.path.join("GRINDLINE", "text", "WHATS_NEW_GRINDLINE_0.7.13-2_QUILL_v1.md"), "WHATS_NEW_GRINDLINE_0.7.13-2_QUILL_v1.md"),
    (os.path.join("GRINDLINE", "text", "WHATS_NEW_GRINDLINE_0.7.13_QUILL_v1.md"), "WHATS_NEW_GRINDLINE_0.7.13_QUILL_v1.md"),
    (os.path.join("GRINDLINE", "design", "grindline_santa_traveller_CLOCK_v1.json"), "grindline_santa_traveller_CLOCK_v1.json"),
    (os.path.join("GRINDLINE", "text", "grindline_holiday_santa_text_QUILL_v1.json"), "grindline_holiday_santa_text_QUILL_v1.json"),
    (os.path.join("GRINDLINE", "text", "grindline_help_and_library_text_QUILL_v1.json"), "grindline_help_and_library_text_QUILL_v1.json"),
    (os.path.join("GRINDLINE", "text", "grindline_shakespeare_screen_fixes_QUILL_v1.json"), "grindline_shakespeare_screen_fixes_QUILL_v1.json"),
    (os.path.join("GRINDLINE", "design", "grindline_living_crosstown_0714_CLOCK_v1.json"), "grindline_living_crosstown_0714_CLOCK_v1.json"),
    (os.path.join("GRINDLINE", "text", "grindline_0714_living_crosstown_text_QUILL_v1.json"), "grindline_0714_living_crosstown_text_QUILL_v1.json"),
    (os.path.join("GRINDLINE", "design", "grindline_projects_favors_0715_CLOCK_v1.json"), "grindline_projects_favors_0715_CLOCK_v1.json"),
    (os.path.join("GRINDLINE", "text", "grindline_0715_projects_favors_text_QUILL_v1.json"), "grindline_0715_projects_favors_text_QUILL_v1.json"),
    (os.path.join("GRINDLINE", "design", "exp_council_CLOCK_v1.json"), "exp_council.json"),
    (os.path.join("GRINDLINE", "text", "exp_council_text_QUILL_v1.json"), "exp_council_text_QUILL_v1.json"),
    (os.path.join("GRINDLINE", "design", "exp_seasons_CLOCK_v1.json"), "exp_seasons.json"),
    (os.path.join("GRINDLINE", "text", "exp_seasons_text_QUILL_v1.json"), "exp_seasons_text_QUILL_v1.json"),
    (os.path.join("GRINDLINE", "design", "exp_coop_CLOCK_v1.json"), "exp_coop.json"),
    (os.path.join("GRINDLINE", "text", "exp_coop_text_QUILL_v1.json"), "exp_coop_text_QUILL_v1.json"),
    (os.path.join("GRINDLINE", "design", "exp_rail_CLOCK_v1.json"), "exp_rail.json"),
    (os.path.join("GRINDLINE", "text", "exp_rail_text_QUILL_v1.json"), "exp_rail_text_QUILL_v1.json"),
]


def candidate_roots(cli_root=None, near=None):
    seen, out_roots = set(), []

    def add(drops_root):
        if not drops_root:
            return
        d = os.path.abspath(drops_root)
        if d not in seen:
            seen.add(d)
            out_roots.append(d)

    for r in (cli_root, os.environ.get("GRINDLINE_ART_SRC")):
        if r:
            p = os.path.abspath(r)
            if os.path.isdir(os.path.join(p, "Art", "GRINDLINE")):
                add(p)
            else:
                add(os.path.join(p, "..", ".."))
    for start in (GAME_DIR, near):
        if not start:
            continue
        d = os.path.abspath(start)
        for _ in range(7):
            for drops in (os.path.join(d, "Drops"), os.path.join(d, "#SS", "Drops")):
                add(drops)
            d = os.path.dirname(d)
    for base in (
        r"G:\My Drive\#SS",
        r"G:\#SS",
        os.path.expanduser(r"~\Google Drive\My Drive\#SS"),
        os.path.expanduser(r"~\My Drive\#SS"),
    ):
        add(os.path.join(base, "Drops"))
    return out_roots


def _needs_update(src, dst, force=False):
    if force or not os.path.isfile(dst):
        return True
    try:
        if os.path.getmtime(src) > os.path.getmtime(dst) + 1.0:
            return True
        if dst.lower().endswith(".png"):
            with open(dst, "rb") as fh:
                if fh.read(8) != b"\x89PNG\r\n\x1a\n":
                    return True
    except Exception:
        return True
    return False


def normalize_copy(src, dst, max_side=MAX_SIDE):
    from PIL import Image
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with Image.open(src) as im:
        im.load()
        conv = im.convert("RGBA")
        if max(conv.size) > max_side:
            conv.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        conv.save(dst, "PNG", optimize=True)


def count_pngs(art_dir):
    total = 0
    if not os.path.isdir(art_dir):
        return 0
    for _root, _dirs, files in os.walk(art_dir):
        for fn in files:
            if fn.lower().endswith(".png"):
                total += 1
    return total


def fetch(drops_root, dest_game, force=False, verbose=True):
    art_root = os.path.join(drops_root, "Art", "GRINDLINE")
    kit_root = os.path.join(drops_root, "GRINDLINE", KIT_SUB)
    audio_cands = [
        os.path.join(drops_root, "Audio", "GRINDLINE", "music_v1"),
        os.path.join(drops_root, "Audio", "GRINDLINE"),
        os.path.join(drops_root, "GRINDLINE", "build_0.7.15_r2", "audio", "music"),
        os.path.join(drops_root, "GRINDLINE", "build_0.7.13", "audio", "music"),
    ]
    dest_art = os.path.join(dest_game, "art")
    dest_audio = os.path.join(dest_game, "audio", "music")

    copied, skipped, failed = 0, 0, []
    jobs = []

    if verbose:
        print(f"[fetch_art] Scanning {art_root} ...", flush=True)

    if os.path.isdir(art_root):
        for sub, dsub in ART_MAP.items():
            sdir = os.path.join(art_root, sub)
            if not os.path.isdir(sdir):
                # 0.7.16 (GEM-613 item 15, Dexter): Drive named Prism's holiday folder "holiday_v1 (1)", so the PC
                # never got art/holiday and Holiday mode drew stand-ins. A folder is also looked for under its
                # " (1)" name; the plain name wins when both are there.
                alt = os.path.join(art_root, sub + " (1)")
                if not os.path.isdir(alt):
                    continue
                sdir = alt
                if verbose:
                    print(f"[fetch_art] {sub}: using the folder named '{sub} (1)'", flush=True)
            for fn in sorted(os.listdir(sdir)):
                if "_ARCHIVED" in fn or fn in SKIP_NAMES or " (" in fn:
                    continue
                low = fn.lower()
                if low.endswith((".png", ".jpg", ".jpeg")):
                    src = os.path.join(sdir, fn)
                    out_fn = (os.path.splitext(fn)[0] + ".png") if low.endswith((".jpg", ".jpeg")) and sub != "town" else fn
                    jobs.append((src, os.path.join(dest_art, dsub, out_fn)))
                    if sub == "holiday_v1" and fn in ("herald_reporter_holiday.png", "holiday_herald_reporter_santa.png", "standee_holiday_santa.png"):
                        jobs.append((src, os.path.join(dest_art, "herald", "herald_reporter_holiday.png")))
                        jobs.append((src, os.path.join(dest_art, "standees", "standee_holiday_santa.png")))
                    if sub == "property":
                        jobs.append((src, os.path.join(dest_art, "property", out_fn)))
                elif sub == "town" and low.endswith(".json"):
                    jobs.append((os.path.join(sdir, fn), os.path.join(dest_art, dsub, fn)))

    if os.path.isdir(kit_root):
        for fn in sorted(os.listdir(kit_root)):
            if fn.startswith("runtime_") and fn.lower().endswith(".png"):
                jobs.append((os.path.join(kit_root, fn), os.path.join(dest_art, KIT_SUB, fn)))

    # 0.7.17: Dexter's painted boards, the plain one and six that change with the week
    boards = os.path.join(drops_root, "GRINDLINE", "board_0.7.17")
    for name in ("a", "snow", "parade", "fair", "park", "market", "boats"):
        src = os.path.join(boards, f"board_mat_v04_{name}.jpg")
        if os.path.isfile(src):
            jobs.append((src, os.path.join(dest_art, "board_kawaii", "board_mat_v04.jpg" if name == "a" else f"board_mat_v04_{name}.jpg")))

    total_jobs = len(jobs)
    if verbose:
        print(f"[fetch_art] Found {total_jobs} Prism art files across {len(ART_MAP)} folders. Syncing & RGBA-normalizing...", flush=True)

    for idx, (src, dst) in enumerate(jobs, 1):
        rel = os.path.relpath(dst, dest_art)
        if not _needs_update(src, dst, force=force):
            skipped += 1
            if verbose and (idx % 50 == 0 or idx == total_jobs):
                print(f"  [{idx}/{total_jobs}] Up-to-date ({copied} updated, {skipped} already current)...", flush=True)
            continue
        try:
            if verbose:
                print(f"  [{idx}/{total_jobs}] Syncing {rel}", flush=True)
            if dst.lower().endswith((".json", ".jpg", ".jpeg")):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
            else:
                sub_name = rel.split(os.sep)[0]
                mx = next((v for k, v in MAX_SIDE_BY_PATH.items() if rel.startswith(k + os.sep) or sub_name == k), None)
                normalize_copy(src, dst, mx or MAX_SIDE_BY_DEST.get(sub_name, MAX_SIDE))
            copied += 1
        except Exception as exc:
            failed.append(f"{src}: {exc}")

    aliased = 0
    for sub_alias in ("cards_banner_v3", "cards_base_v2", "ui_0715"):
        cdir = os.path.join(dest_art, sub_alias)
        if not os.path.isdir(cdir):
            continue
        for group in CARD_ALIAS_GROUPS:
            present = next((fn for fn in group if os.path.isfile(os.path.join(cdir, fn))), None)
            if not present:
                continue
            sp = os.path.join(cdir, present)
            for fn in group:
                dp = os.path.join(cdir, fn)
                if not os.path.isfile(dp):
                    shutil.copy2(sp, dp)
                    aliased += 1
                    copied += 1
    if verbose and aliased:
        print(f"[fetch_art] Applied {aliased} bidirectional card & keepsake filename aliases.", flush=True)

    for audio_root in audio_cands:
        if not os.path.isdir(audio_root):
            continue
        tracks = [fn for fn in sorted(os.listdir(audio_root)) if fn.lower().endswith((".ogg", ".wav", ".json")) and "_ARCHIVED" not in fn]
        if not tracks:
            continue
        os.makedirs(dest_audio, exist_ok=True)
        for tidx, fn in enumerate(tracks, 1):
            sp = os.path.join(audio_root, fn)
            dp = os.path.join(dest_audio, fn)
            if _needs_update(sp, dp, force=force):
                if verbose:
                    print(f"  [audio {tidx}/{len(tracks)}] Syncing {fn}", flush=True)
                shutil.copy2(sp, dp)
                copied += 1
        break

    for rel_src, dst_fn in TEXT_AND_DESIGN_FILES:
        sp = os.path.join(drops_root, rel_src)
        dp = os.path.join(dest_game, dst_fn)
        # 0.7.17: the build brings its own, newer words and rules; the file in Drops only fills a gap. A Drops file with a
        # later date used to replace the build's.
        if os.path.isfile(sp) and not os.path.isfile(dp):
            shutil.copy2(sp, dp)
            copied += 1

    png_total = count_pngs(dest_art)
    if verbose:
        barn_ok = os.path.isfile(os.path.join(dest_art, "standees", "standee_barnaby.png"))
        santa_ok = os.path.isfile(os.path.join(dest_art, "standees", "standee_holiday_santa.png"))
        extra_st = len([f for f in (os.listdir(os.path.join(dest_art, "standees")) if os.path.isdir(os.path.join(dest_art, "standees")) else []) if f.lower().startswith("standee_player_")])
        banner_n = len([f for f in (os.listdir(os.path.join(dest_art, "cards_banner_v3")) if os.path.isdir(os.path.join(dest_art, "cards_banner_v3")) else []) if f.lower().endswith(".png")])
        ogg_n = len([f for f in (os.listdir(dest_audio) if os.path.isdir(dest_audio) else []) if f.lower().endswith(".ogg")])
        print(f"[fetch_art] Standee check: barnaby={barn_ok} | holiday_santa={santa_ok} | player_standees={extra_st}", flush=True)
        print(f"[fetch_art] Banner cards: {banner_n} in art/cards_banner_v3/ | Audio check: {ogg_n}/10 .ogg tracks ready in audio/music/", flush=True)
        print(f"[fetch_art] Total PNGs in art/: {png_total}", flush=True)
        print(f"[fetch_art] Complete. {copied} updated, {skipped} up-to-date, {len(failed)} failed.", flush=True)
        for err in failed[:5]:
            print(f"  [WARN] {err}", flush=True)
    return copied, skipped, failed, png_total


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    force = "--force" in argv
    dest_game = GAME_DIR
    if "--dest" in argv:
        dest_game = os.path.abspath(argv[argv.index("--dest") + 1])
    near = argv[argv.index("--near") + 1] if "--near" in argv else None
    pos = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in ("--dest", "--near"))]
    cli_root = pos[0] if pos else None

    try:
        import PIL  # noqa: F401
    except ImportError:
        print("[ERROR] [fetch_art] Pillow (PIL) is NOT installed in this Python environment.", flush=True)
        print("[ERROR] Install Pillow (pip install pillow) using Python 3.12 or 3.13 and re-run Install-Game.cmd.", flush=True)
        return 1

    for drops_root in candidate_roots(cli_root, near):
        if os.path.isdir(os.path.join(drops_root, "Art", "GRINDLINE")):
            _copied, _skipped, failed, png_total = fetch(drops_root, dest_game, force=force, verbose=True)
            if failed and png_total == 0:
                print("[ERROR] [fetch_art] Art sync failed with 0 PNGs written.", flush=True)
                return 1
            return 0
    print("[ERROR] [fetch_art] Could not find #SS/Drops/Art/GRINDLINE on this PC.", flush=True)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

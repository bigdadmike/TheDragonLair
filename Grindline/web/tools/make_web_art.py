"""GRINDLINE browser copy (GEM-372, 2026-12-22): shrink the game's art to web size.

    python Grindline/web/tools/make_web_art.py <standees dir> <loading dir> <out dir> [extra cards dir] [stores dir]

Card faces come from Grindline/art/cards_base_v2 (480x640) and go out at 240x320 WebP, about 15 KB each.
Standees (864x1152 with clear margins) are trimmed to the figure and go out 384 px tall. Loading scenes go out
1280 wide. Prism's files are not changed; this only writes small copies for the page. A manifest lists what exists,
so the page asks only for pictures that are there and falls back to its plain card or pawn otherwise.
"""
import json
import os
import sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, "..", ".."))


def save_webp(im, path, q=80):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, "WEBP", quality=q, method=6)


# Prism's faces that carry no title banner; the page prints the card name on these.
NO_TITLE = {"st_midday", "st_weekend", "st_float", "st_training", "st_short", "st_studygroup", "st_auditclass"}


def cards(out, extra=None):
    """Repo faces first; an optional extra folder (Prism's newer starter faces from #SS Drops/Art) fills gaps only."""
    done = []
    for src in [os.path.join(GAME, "art", "cards_base_v2")] + ([extra] if extra and os.path.isdir(extra) else []):
        for fn in sorted(os.listdir(src)):
            if not fn.lower().endswith(".png") or fn.startswith("sheet_") or fn[:-4] in done:
                continue
            im = Image.open(os.path.join(src, fn)).convert("RGB").resize((240, 320), Image.LANCZOS)
            save_webp(im, os.path.join(out, "cards", fn[:-4] + ".webp"), 78)
            done.append(fn[:-4])
    return done


def standees(src, out):
    done = []
    for fn in sorted(os.listdir(src)):
        if not fn.lower().endswith(".png"):
            continue
        im = Image.open(os.path.join(src, fn)).convert("RGBA")
        box = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
        if box:
            im = im.crop(box)
        h = 384
        w = max(1, round(im.width * h / im.height))
        im = im.resize((w, h), Image.LANCZOS)
        save_webp(im, os.path.join(out, "standees", fn[:-4] + ".webp"), 82)
        done.append({"id": fn[:-4], "w": w, "h": h})
    return done


def scenes(src, out):
    done = []
    for fn in sorted(os.listdir(src)):
        if not fn.lower().endswith((".png", ".jpg", ".jpeg")):
            continue
        im = Image.open(os.path.join(src, fn)).convert("RGB")
        w = 1280
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        stem = os.path.splitext(fn)[0]
        save_webp(im, os.path.join(out, "loading", stem + ".webp"), 76)
        done.append(stem)
    return done


def nightmarket(out):
    src = os.path.join(GAME, "art", "exp_nightmarket")
    done = []
    for fn in sorted(os.listdir(src)):
        if fn.lower().endswith(".png"):
            im = Image.open(os.path.join(src, fn)).convert("RGBA")
            im.thumbnail((320, 320), Image.LANCZOS)
            save_webp(im, os.path.join(out, "nightmarket", fn[:-4] + ".webp"), 80)
            done.append(fn[:-4])
    return done


def homes_and_property(out):
    done = []
    for sub, dst in ((os.path.join("art", "homes"), "homes"), (os.path.join("art", "board_kawaii", "property"), "property")):
        src = os.path.join(GAME, sub)
        if not os.path.isdir(src):
            continue
        for fn in sorted(os.listdir(src)):
            if fn.lower().endswith(".png"):
                im = Image.open(os.path.join(src, fn)).convert("RGBA")
                im.thumbnail((384, 384), Image.LANCZOS)
                save_webp(im, os.path.join(out, dst, fn[:-4] + ".webp"), 80)
                done.append(dst + "/" + fn[:-4])
    return done


def stores(src, out):
    """Prism's store fronts (Drops/Art/GRINDLINE store_*.png): one tile picture per shop, 480 wide."""
    done = []
    for fn in sorted(os.listdir(src)):
        if fn.lower().startswith("store_") and fn.lower().endswith(".png"):
            im = Image.open(os.path.join(src, fn)).convert("RGBA")
            box = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
            if box:
                im = im.crop(box)
            im.thumbnail((480, 480), Image.LANCZOS)
            save_webp(im, os.path.join(out, "stores", fn[:-4] + ".webp"), 80)
            done.append(fn[:-4])
    return done


def main():
    st_dir, ld_dir, out = sys.argv[1], sys.argv[2], sys.argv[3]
    extra = sys.argv[4] if len(sys.argv) > 4 else None
    store_dir = sys.argv[5] if len(sys.argv) > 5 else None
    faces = cards(out, extra)
    man = {"cards": faces, "untitled": sorted(NO_TITLE & set(faces)), "standees": standees(st_dir, out) if os.path.isdir(st_dir) else [],
           "loading": scenes(ld_dir, out) if os.path.isdir(ld_dir) else [], "nightmarket": nightmarket(out),
           "stores": stores(store_dir, out) if store_dir and os.path.isdir(store_dir) else [],
           "other": homes_and_property(out)}
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(man, fh, indent=1)
    print({k: len(v) for k, v in man.items()})


if __name__ == "__main__":
    main()

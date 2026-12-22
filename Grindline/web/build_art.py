#!/usr/bin/env python3
"""GRINDLINE web art pack: shrinks the game's art to browser size and writes a manifest.

    python3 Grindline/web/build_art.py <game art folder> <out folder> [group ...] [--budget SECONDS]

<game art folder> is an installed game's art/ (Install-Game.cmd has already gathered the team's art there).
<out folder> gets one sub-folder per group of .webp files and art-manifest.json. Run it again any time:
files already made and newer than their source are skipped, so it resumes where it stopped.

The page loads art-manifest.json once and then fetches a picture only when it is first shown
(Grindline/web/art.js), so the size that matters at start-up is the manifest and the title screen.
The desktop game's files are never changed. Needs Pillow with WebP.
"""
import json
import os
import sys
import time

from PIL import Image

# group -> (source sub-folders in priority order, longest side in px, WebP quality, also make a thumb this size or 0)
# TRIM groups are cut to the painted figure first (standees stand on the table by their feet).
TRIM = {"standees": 384}   # group -> finished height in px
CROP = {"chrome", "kit"}    # cut to the painted part after shrinking (frames and buttons come on big clear canvases)
GROUPS = {
    # card faces: the banner-title frame (v3) wins over the older full-art frame (v2) for the same card
    "cards": (["cards_banner_v3", "cards_base_v2"], 640, 80, 320),
    "standees": (["standees"], 420, 84, 0),
    # 0.7.4 set: store fronts, stock tickers, portraits, policies, season and district plates
    "extras": (["074"], 512, 84, 0),
    "loading": (["loading"], 1600, 80, 0),
    "chrome": (["ui_chrome_v4"], 1024, 86, 0),
    "kit": (["ui_kit_v3"], 1024, 86, 0),
    "ui": (["ui_0715", "ui_0714", "ui_0710", "ui_077", "ui_076", "ui"], 512, 86, 0),
    "create": (["char_creation"], 384, 86, 0),
    "homes": (["homes"], 1024, 80, 0),
    "property": (["property", os.path.join("board_kawaii", "property")], 640, 82, 0),
    "herald": (["herald"], 1200, 82, 0),
    "nightmarket": (["exp_nightmarket"], 768, 82, 0),
    "council": (["exp_council"], 768, 82, 0),
    "seasons": (["exp_seasons"], 768, 82, 0),
    "coop": (["exp_coop"], 768, 82, 0),
    "rail": (["exp_rail"], 768, 82, 0),
    "squares": ([os.path.join("board_kawaii", "squares")], 256, 84, 0),
    "stickers": ([os.path.join("board_kawaii", "stickers")], 256, 84, 0),
}


def shrink(src, dst, side, q, trim=0, crop=False):
    with Image.open(src) as im:
        im.load()
        has_alpha = im.mode in ("RGBA", "LA", "P") and "A" in im.convert("RGBA").getbands() and im.convert("RGBA").getextrema()[3][0] < 255
        im = im.convert("RGBA" if has_alpha else "RGB")
        if trim and has_alpha:
            box = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
            if box:
                im = im.crop(box)
            im = im.resize((max(1, round(im.width * trim / im.height)), trim), Image.LANCZOS)
        elif max(im.size) > side:
            im.thumbnail((side, side), Image.LANCZOS)
        if crop and has_alpha:
            box = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
            if box:
                im = im.crop(box)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        im.save(dst, "WEBP", quality=q, method=4)
        return im.size


def main(argv):
    budget = 1e9
    if "--budget" in argv:
        i = argv.index("--budget")
        budget = float(argv[i + 1])
        del argv[i:i + 2]
    art, out = argv[0], argv[1]
    want = argv[2:] or list(GROUPS)
    t0 = time.time()
    mpath = os.path.join(out, "art-manifest.json")
    man = json.load(open(mpath)) if os.path.exists(mpath) else {}
    left = 0
    for g in want:
        subs, side, q, thumb = GROUPS[g]
        seen = {}
        for sub in subs:
            d = os.path.join(art, sub)
            if not os.path.isdir(d):
                continue
            for fn in sorted(os.listdir(d)):
                key = os.path.splitext(fn)[0]
                if fn.lower().endswith((".png", ".jpg", ".jpeg")) and " (" not in fn and not fn.startswith("sheet_") and key not in seen:
                    seen[key] = os.path.join(d, fn)
        entries = man.get(g, {})
        for key, src in seen.items():
            dst = os.path.join(out, g, key + ".webp")
            if key in entries and os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
                continue
            if time.time() - t0 > budget:
                left += 1
                continue
            try:
                w, h = shrink(src, dst, side, q, TRIM.get(g, 0), g in CROP)
                e = {"f": "%s/%s.webp" % (g, key), "w": w, "h": h, "b": os.path.getsize(dst)}
                if thumb:
                    tw, th = shrink(src, os.path.join(out, g, "t", key + ".webp"), thumb, 74)
                    e["t"] = "%s/t/%s.webp" % (g, key)
                entries[key] = e
            except Exception as exc:  # an unreadable picture: leave it out, the page draws its stand-in
                print("  skipped %s: %s" % (src, exc))
        man[g] = dict(sorted(entries.items()))
        os.makedirs(out, exist_ok=True)
        with open(mpath, "w") as f:
            json.dump(man, f, separators=(",", ":"), sort_keys=True)
        print("%-12s %4d pictures %7.2f MB" % (g, len(entries), sum(e["b"] for e in entries.values()) / 1048576))
    print("left for the next run: %d" % left if left else "all asked groups done", "| %.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main(sys.argv[1:])

"""GRINDLINE browser copy (GEM-378): lay the committed web art pack out for the page.

    python3 Grindline/web/tools/pack_page_art.py <out dir>      (build.sh passes <play>/art/web)

Grindline/web/artpack/ is made on a PC that has the game installed, by Grindline/web/build_art.py
(it shrinks all of the game's art to WebP and writes art-manifest.json). This script copies the pack
into the page and writes manifest.json in the shape the page's loadArt() reads (GEM-372), so the page
gets every card face, standee, scene and store front without the studio's Drive folders.
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.abspath(os.path.join(HERE, "..", "artpack"))
# Faces painted without a title banner; the page prints the card name on these (old 3:4 frame only).
NO_TITLE = {"st_midday", "st_weekend", "st_float", "st_training", "st_short", "st_studygroup", "st_auditclass"}


def main(out):
    man = json.load(open(os.path.join(PACK, "art-manifest.json")))
    if os.path.isdir(out):
        shutil.rmtree(out)
    shutil.copytree(PACK, out)
    # the hand shows the small faces; the big ones are for the preview
    os.rename(os.path.join(out, "cards"), os.path.join(out, "cards_big"))
    os.rename(os.path.join(out, "cards_big", "t"), os.path.join(out, "cards"))
    os.makedirs(os.path.join(out, "stores"), exist_ok=True)
    stores = sorted(k for k in man.get("extras", {}) if k.startswith("store_"))
    for k in stores:
        shutil.copyfile(os.path.join(out, "extras", k + ".webp"), os.path.join(out, "stores", k + ".webp"))
    cards = man.get("cards", {})
    page = {
        "cards": sorted(cards),
        "untitled": sorted(k for k in NO_TITLE if k in cards and cards[k]["w"] / cards[k]["h"] > 0.72),
        "standees": [{"id": k, "w": v["w"], "h": v["h"]} for k, v in sorted(man.get("standees", {}).items())],
        "loading": sorted(man.get("loading", {})),
        "nightmarket": sorted(man.get("nightmarket", {})),
        "stores": stores,
        "other": ["homes/" + k for k in sorted(man.get("homes", {}))] + ["property/" + k for k in sorted(man.get("property", {}))],
        "pack": 1,   # the full pack is here: cards_big/ and art-manifest.json exist
    }
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(page, fh, separators=(",", ":"))
    print({k: (len(v) if hasattr(v, "__len__") else v) for k, v in page.items()})


if __name__ == "__main__":
    main(sys.argv[1])

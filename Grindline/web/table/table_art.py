#!/usr/bin/env python3
"""GRINDLINE browser copy: the pictures of the table, at the size the table shows them.
    python3 table_art.py <game art folder> <out folder>
The game's own files are never changed. Cards: <id>.webp is the picture in the hand, <id>@full.webp the painted card, fetched only when opened."""
import json, os, sys
from PIL import Image, ImageDraw

CROP = (.10, .235, .90, .76)                     # the picture inside a painted card, as in grindline_bigprint.CROP
SRC, OUT = sys.argv[1], sys.argv[2]
total = {"first": 0, "later": 0}


def save(im, rel, size=None, q=84, later=False):
    alpha = im.mode in ("RGBA", "LA", "P") and im.convert("RGBA").getchannel("A").getextrema()[0] < 255
    im = im.convert("RGBA" if alpha else "RGB")
    if size and max(im.size) > size:
        im.thumbnail((size, size), Image.LANCZOS)
    p = os.path.join(OUT, rel + ".webp")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    im.save(p, "WEBP", quality=q, method=5)
    total["later" if later else "first"] += os.path.getsize(p)


def src(rel):
    return Image.open(os.path.join(SRC, rel))


def tight(im):
    im = im.convert("RGBA")
    return im.crop(im.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox())


BK = "board_kawaii/"
save(src(BK + "board_mat_v05.jpg"), "board", 2048, 80)
save(tight(src(BK + "landmarks/station.png")), "station", 600)
for d in ("southside", "northgate", "midtown", "harborline"):
    save(src(BK + "plot_%s.png" % d), "plot_" + d, 400)
for i in range(40):
    im = src(BK + "squares/square_%02d.png" % i).convert("RGBA").resize((384, 384), Image.LANCZOS)
    m = Image.new("L", (1536, 1536), 0)
    ImageDraw.Draw(m).rounded_rectangle((16, 16, 1519, 1519), 210, fill=255)
    im.putalpha(m.resize((384, 384), Image.LANCZOS))
    save(im, "sq/%02d" % i)
    save(tight(src(BK + "landmarks/stop_%02d.png" % i)), "stop/%02d" % i, 400)
faces = {}
for f in sorted(os.listdir(os.path.join(SRC, "standees"))):
    if f.startswith("standee_") and "prop" not in f:
        n, im = f[8:-4], tight(src("standees/" + f))
        core = n in ("you", "tanner", "sloane", "devon", "barnaby")
        save(im, "who/" + n, 512, later=not core)
        w = int(im.width * .74)                                   # the head: a square at the top of the figure
        x = (im.width - w) // 2
        save(im.crop((x, 0, x + w, w)), "face/" + n, 128, later=not core)
for a, b in (("bankroll", "cash"), ("clout", "clout"), ("credentials", "cred"), ("joy", "joy"), ("clock_hours", "hours")):
    save(tight(src("ui/icon_%s.png" % a)), "icon_" + b, 128)
save(tight(src("ui_chrome_v4/frame_card_tray.png")), "tray", 1400)
save(tight(src("ui_chrome_v4/btn_accent_coral.png")), "end", 700)
save(tight(src("ui_0710/market_button.png")), "market", 160)
# the windows: shops, the Herald, favors, weekend projects, buildings, and the things to do at a home
win = [("074", "store_"), ("homes", "clerk_"), ("herald", "herald_reporter"), ("ui_0715", ""), ("property", "bld_"), ("standees", "standee_prop_")]
names = []
for d, start in win:
    for f in sorted(os.listdir(os.path.join(SRC, d))):
        if f.startswith(start) and f.endswith(".png"):
            save(tight(src(d + "/" + f)), "win/" + f[:-4], 420, 82, later=True)
            names.append(f[:-4])
with open(os.path.join(OUT, "win.json"), "w", encoding="utf-8") as f:
    json.dump(names, f)
cards = {}
for d in ("cards_banner_v3", "cards_base_v2"):
    for f in sorted(os.listdir(os.path.join(SRC, d))):
        n = f.rsplit(".", 1)[0]
        n = n[5:] if n.startswith("card_") else n
        if not f.endswith((".png", ".jpg")) or n in cards:
            continue
        im = src(d + "/" + f).convert("RGB")
        w, h = im.size
        c = im.crop((int(w * CROP[0]), int(h * CROP[1]), int(w * CROP[2]), int(h * CROP[3])))
        t = int(c.width * 78 / 126)                               # the hand shows a wide strip from the middle
        c = c.crop((0, (c.height - t) // 2, c.width, (c.height - t) // 2 + t))
        save(c, "card/" + n, 320, 80, later=True)
        save(im, "card/" + n + "@full", 768, 78, later=True)
        cards[n] = 1
with open(os.path.join(OUT, "cards.json"), "w", encoding="utf-8") as f:
    json.dump(sorted(cards), f)
print("table art: %.1f MB with the first screen, %.1f MB fetched as cards are seen (%d cards)" % (total["first"] / 1e6, total["later"] / 1e6, len(cards)))

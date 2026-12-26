#!/usr/bin/env python3
"""GEM-716: the painting in the middle of the hovered card, and the whole card beside the play window. No window needed:
the card painter and the full card are read from the game's own files and run on every painting that is here."""
import ast, glob, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from PIL import Image, ImageChops
import grindline_ui0717_table as T
import grindline_fullart080 as F

bad = 0


def ok(name, cond, more=""):
    global bad
    bad += not cond
    print(("PASS " if cond else "FAIL ") + name + (f"  ({more})" if more else ""))


src = open(os.path.join(HERE, "grindline3d.py"), encoding="utf-8").read()
ok("the painter gives the painting the room that the words leave", "painted=None" in src and "270 + more" in src)
ok("the words keep 24 or more on a painted card", "for sz in (28, 26, 24):" in src)
ok("nothing flips the art away any more", "_wrap_flip" not in open(os.path.join(HERE, "grindline_ui073.py"), encoding="utf-8").read())
ok("the full card is put in", "_FULLART080.install(globals())" in src)

paint = sorted(glob.glob(os.path.join(HERE, "art", "cards_base_v2", "*.png")))
if not paint:                     # the code zip carries no pictures: make one of each shape
    tmp = {}
    for n, size in (("tall", (832, 1248)), ("wide", (480, 640))):
        im = Image.new("RGB", size, (200, 220, 240))
        im.paste((250, 20, 20), (size[0] // 2 - 20, int(size[1] * 0.45), size[0] // 2 + 20, int(size[1] * 0.55)))
        tmp[n] = im
    T._ST["whole"] = {k: (v, k, "banner") for k, v in tmp.items()}
    names = list(tmp)
else:
    names = [os.path.basename(p)[:-4] for p in paint]
off = []
for n in names:
    fit = T.big_picture({"id": n})
    if fit is None:
        off.append((n, "no picture"))
        continue
    for w, h in ((392, 151), (392, 227), (392, 301)):
        if fit(w, h).size != (w, h):
            off.append((n, w, h))
ok(f"every painting fills every window size ({len(names)})", not off, str(off[:4]) if off else "")

# where the window stands on the painting: the same room left and right, below the banner, above the bottom frame
probe = Image.new("RGB", (480, 640))
probe.putdata([(x * 255 // 479, y * 255 // 639, 0) for y in range(640) for x in range(480)])
tall = probe.resize((832, 1248))
for label, im, top in (("3 by 4", probe, 0.26), ("2 by 3", tall, 0.29)):
    T._ST["whole"]["probe"] = (im, "probe", "banner")
    for h in (151, 227, 301):
        p = T.big_picture({"id": "probe"})(392, h)
        l, r = p.getpixel((0, h // 2))[0] / 255, p.getpixel((391, h // 2))[0] / 255
        t, b = p.getpixel((196, 0))[1] / 255, p.getpixel((196, h - 1))[1] / 255
        ok(f"{label}, window {h} high: in the middle, clear of the banner and the frame", abs(l - (1 - r)) < 0.02 and t > top and b < 0.96,
           f"left {l:.2f} right {1 - r:.2f} top {t:.2f} bottom {b:.2f}")

from PIL import ImageFont
FONT = next((p for p in glob.glob(os.path.join(HERE, "**", "*.ttf"), recursive=True)), None)
F._G = {"_load_ui_font": lambda s, **k: ImageFont.truetype(FONT, s) if FONT else ImageFont.load_default(s), "FULL_ART_ALIASES": {}}
T._ST["whole"]["borrow"] = (probe, "c_other", "banner")
own, _ = F.full_card({"id": "probe", "name": "Probe"})
bor, _ = F.full_card({"id": "borrow", "name": "Weekend Flip"})
ok("a borrowed painting gets this card's own name", ImageChops.difference(own.convert("RGB").resize((240, 320)), bor.convert("RGB").resize((240, 320))).crop((30, 30, 210, 80)).getbbox() is not None)
ok("a painting of its own is left alone", own.width / own.height == 832 / 1248 or abs(own.width / own.height - 0.75) < 0.01)
for ratio in (0.667, 0.716, 0.75):
    w = F.H_UI * ratio
    ok(f"a card {ratio} wide stands clear of the players' list and the play window", F.RIGHT - w > -0.53 and F.RIGHT < -0.055)
print("ALL PASS" if not bad else f"{bad} FAILED")
sys.exit(bool(bad))

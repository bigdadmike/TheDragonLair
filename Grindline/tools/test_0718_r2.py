#!/usr/bin/env python3
"""0.7.18 r2: a shop says what just happened (the roll, the wheel, the thing you bought), and a way that is shut looks shut and says why."""
import os
import re
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE]
import grindline_bigprint as B  # noqa: E402

BAD = 0


def ok(what, good, more=""):
    global BAD
    print(("ok    " if good else "FAIL  ") + what + (f"   [{more}]" if more and not good else ""))
    BAD += not good


said = []
real = B.write


def spy(d, x, y, t, *a, **k):
    said.append((str(t), k.get("tag")))
    return real(d, x, y, t, *a, **k)


B.write = spy
opts = [{"key": "1", "label": "Thrift Suit", "button_label": "Thrift Suit \u00b7 $60", "cost": "$60", "effect": "+1 on interviews", "category": "item"},
        {"key": "2", "label": "Used Bike", "button_label": "Used Bike \u00b7 $90", "cost": "$90", "effect": "+1 hour", "category": "bargain"},
        {"key": "h", "label": "Haggle", "button_label": "Haggle. 25% off one item on 14+", "category": "action", "disabled": True, "disabled_reason": "Already haggled this week"},
        {"key": "", "label": "Leave", "button_label": "Leave", "category": "leave"}]
roll = "Rolled 3 +3 = 6. Prices just went up 10%. The owner is already on the phone to the Ticker."
for mid, title in (("shop_visit", "Pawn & Refurb"), ("news_counter_shop", "Corner Bodega"), ("desk_gear", "Gear")):
    said.clear()
    im, hits = B.paint({"id": mid, "title": title, "subtitle": "Everything here was somebody's.", "options": opts, "news": [roll]})[:2]
    ok(f"{title}: the roll is on the window", any(t == roll for t, _ in said), str(said[:6]))
    ok(f"{title}: the shut way says why", any("Already haggled this week" in t for t, _ in said))
    ok(f"{title}: the shut way can't be pressed", any(h[1] == "h" and h[2] for h in hits), str(hits))
    said.clear()
    B.paint({"id": mid, "title": title, "subtitle": "Everything here was somebody's.", "options": opts})
    ok(f"{title}: with nothing to tell, the shop's own line is back", any("Everything here was somebody" in t for t, _ in said))
# the lines the shop itself says reach the window: "+3 = 6" was taken for "y = take it" and thrown away
src = open(os.path.join(HERE, "grindline3d.py"), encoding="utf-8").read()
ns = {"re": re}
for f in ("_no_bang", "_window_note_0716", "news_lines_0716"):
    exec(re.search(r"^def %s\(.*?(?=^\S)" % f, src, re.S | re.M).group(0), ns)
shop = re.findall(r'self\.say\(f?"   ((?:Rolled|The wheel|Bought|You bought)[^"]*)"', open(os.path.join(HERE, "grindline_shop.py"), encoding="utf-8").read())
fill = lambda t: re.sub(r"\{[^}]*\}", "7", t)
ok("the shop has lines to say", len(shop) >= 5, str(shop))
for t in shop:
    ok("reaches the window: " + fill(t)[:70], ns["news_lines_0716"](["   " + fill(t)], "A bargain is half price, but 1 in 6 has a flaw.", opts) == [ns["_no_bang"](fill(t))])
for t in ("y = take it, Enter = stay", "h = haggle", "Take it (y/n)?"):
    ok("a typing hint still stays out: " + t, ns["news_lines_0716"]([t], "", opts) == [])
ok("Haggle Success is in large print", B.KIND.get("shop_haggle_pick") == "choice")
print("ALL PASS" if not BAD else f"{BAD} FAILED")
sys.exit(1 if BAD else 0)

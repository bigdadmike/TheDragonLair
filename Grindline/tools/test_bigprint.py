"""Every window the bots met in 8 seasons, plus the six steps of the start, painted without the game.
Run beside grindline3d.py:  python3 test_bigprint.py bigprint_menus.json [folder for pictures]
Fails if any word does not fit its box, a button leaves the window, two buttons overlap, or an answer has no button."""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())
import grindline_bigprint as B
B.PART_2_ON = B.PART_3_ON = True          # the test looks at every part, whatever the switches say

_file = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "bigprint_menus.json")
menus, out = json.load(open(_file, encoding="utf-8")), (sys.argv[2] if len(sys.argv) > 2 else None)
n = bad = 0
PART = os.environ.get("BIGPRINT_PART")                       # four processes, a quarter of the windows each
if PART is None and len(sys.argv) < 2 and hasattr(os, "fork"):
    import subprocess
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, BIGPRINT_PART=str(k)), stdout=subprocess.PIPE, text=True) for k in range(4)]
    outs = [q.communicate()[0].strip().split("\n") for q in ps]
    for o in outs:
        print("\n".join(o[:-1])) if o[:-1] else None
    n, bad = (sum(int(o[-1].split()[j]) for o in outs) for j in (0, 3))
    print("%d windows painted, %d wrong" % (n, bad))
    sys.exit(1 if bad or n < 700 or any(q.returncode for q in ps) else 0)
seen = 0
for mid, some in menus.items():
    if mid not in B.KIND:
        continue
    for i, m in enumerate(some):
        seen += 1
        if PART is not None and seen % 4 != int(PART):
            continue
        B.OVER.clear()
        pics = {p: im for p, im in ((p, B.find(k, w) if k not in ("art", "home") else None) for p, (k, w) in B.wanted(m).items()) if im is not None}
        im, hits = B.paint(m, pics, "Cash $12,128")
        n += 1
        why = list(B.OVER)
        why += ["outside"] if any(b[0] < 0 or b[1] < 0 or b[2] > im.width or b[3] > im.height for b, *_ in hits) else []
        why += ["overlap"] if any(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3] for x, (a, *_r) in enumerate(hits) for b, *_s in hits[x + 1:]) else []
        if mid in ("week_closed", "cc_name", "heart_rename_input", "commute_roll", "desk_stocks"):       # the game hands these their own buttons
            want = [h[1] for h in hits]
        elif mid == "market_hub":
            want = [t["key"] for t in m["tiles"]] + ["close"]
        else:
            want = [str(o.get("key", "")) for o in m.get("options") or []]
        why += ["answers"] if sorted(want) != sorted(h[1] for h in hits) else []
        if why:
            bad += 1
            print(mid, i, m.get("title"), why)
        if out and i < 2:
            im.save(os.path.join(out, "bp_%s_%d.png" % (mid, i)))
print("%d windows painted, %d wrong" % (n, bad))
sys.exit(1 if bad else 0)

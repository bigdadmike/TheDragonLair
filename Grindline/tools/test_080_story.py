#!/usr/bin/env python3
"""0.8.0, step 2: the main story and the nine doors that a feat opens. Every door is taken once in every season length, and none is there without its feat."""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
os.chdir(HERE)
import bots_0717 as B, grindline_play as gp, grindline_rules0717 as R, grindline_story0718 as S  # noqa: E402
import grindline_skills080 as SK  # noqa: E402
BAD = 0


def ok(what, good, more=""):
    global BAD
    print(("ok    " if good else "FAIL  ") + what + (f"   [{more}]" if more and not good else ""))
    BAD += not good


doors = R.load_json(S.DOORS, HERE)["scenes"]
main = R.load_json(S.MAIN, HERE)
seen, log = [], []
_menu, _tell, _apply = gp.set_menu, gp.tell, None


def menu(m):
    if m and m.get("story"):
        p = gp.PLAY["me"]
        seen.append((m["dilemma_id"], [o["label"] for o in m["options"]], [o.get("feat") for o in m["options"]], [o["effect"] for o in m["options"]], p.cash))
    return _menu(m)


gp.set_menu = menu
gp.tell = lambda p, title, lines, **k: (log.append((title, " ".join(str(x) for x in lines))), _tell(p, title, lines, **k))[1]
cls = next(v for v in vars(SK).values() if isinstance(v, type) and "has" in vars(v))
_has = cls.has
want = {o["only_if_feat"] for o in doors.values()}
for mode in ("classic_24", "standard_36", "extended_48"):
    for feats in (True, False):
        seen.clear(); log.clear()
        cls.has = (lambda self, p, f, *a: (f in want and p is gp.PLAY.get("me")) or (f not in want and _has(self, p, f, *a))) if feats else (lambda self, p, f, *a: f not in want and _has(self, p, f, *a))
        try:
            B.season(8100, "casual", "thick", mode, folder=HERE, road={k: v["label"] for k, v in doors.items()} if feats else {}, finish=True, keep=True)
        finally:
            cls.has = _has
        by = {s[0]: s for s in seen}
        st, h = gp.R17.get("story"), gp.HEART
        here = [s for s in doors if s in st.done]
        if feats:
            missing = [s for s in here if s not in by or not any(by[s][2])]
            ok(f"{mode}: every scene that played had its door, last in the list", here and not missing and all(by[s][2][-1] for s in here), str(missing))
            ok(f"{mode}: all nine doors came up", len(here) == 9, str(set(doors) - set(here)))
            names = {h._names_in(doors[s]["label"]) for s in here}
            taken = {c for w, c in h.life if any(h._names_in(doors[s]["label"])[1:] in h._names_in(c) or doors[s]["label"][1:] in c for s in here)}
            ok(f"{mode}: every door was taken, and the last page can say so", len(taken) == len(here), f"{len(taken)} of {len(here)}: {sorted(names)}")
            bad = [s for s in here if not by[s][3][-1].startswith(by[s][2][-1] + ". ")]
            ok(f"{mode}: the button names the feat and says what it does", not bad, str([by[s][3][-1] for s in bad]))
            fl = [f for s in here for f in ([doors[s]["effects"]["flag"]] if isinstance(doors[s]["effects"].get("flag"), str) else doors[s]["effects"].get("flag") or [])]
            ok(f"{mode}: what you did is remembered", all(f in h.flags for f in fl), str([f for f in fl if f not in h.flags]))
            if "-v" in sys.argv:
                for s in here: print("     ", by[s][0], "|", by[s][1][-1], "|", by[s][3][-1])
        else:
            ok(f"{mode}: without the feats, no door", not any(any(s[2]) for s in seen), "")
        ends = st.last_page()
        ok(f"{mode}, {'doors' if feats else 'no doors'}: the last page has its ending, and no word is missing",
           len(ends) == 2 and not any("{" in x for x in ends) and not any("{" in t or "None" in t for _, t in log), str(ends)[:200])
print("ALL PASS" if not BAD else f"{BAD} FAILED")
sys.exit(1 if BAD else 0)

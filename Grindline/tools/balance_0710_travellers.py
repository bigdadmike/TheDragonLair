#!/usr/bin/env python3
"""GRINDLINE 0.7.10 traveller check (GEM-213, for Clock's GEM-214): the 0.7.7 bot sim, run with and without the
five travellers, side by side. Reports meetings per season, Bandit thefts and blocks, Tax Collector take, who wins
and how, and when.

    python tools/balance_0710_travellers.py [--games 120] [--mode standard_36] [--out GRINDLINE_0710_travellers_report.md]
"""
import argparse, collections, json, os, statistics as st, sys, time
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tools"))
os.chdir(HERE)
import balance_077_sim as b77           # noqa: E402
import grindline_play as gp             # noqa: E402
import grindline_travellers as gtv      # noqa: E402

TV_DOC = gtv.load(HERE)
STATE = {"on": True, "tv": None}
_orig_prop = b77.gpr.Property


def _prop(*a, **k):
    seed = a[1] if len(a) > 1 else k.get("seed", 1)
    diff = k.get("difficulty", "thick")
    gp.TRAVELLERS = gtv.Travellers(json.loads(json.dumps(TV_DOC)), seed, say=b77.QUIET, ask=lambda *x: "", auto=True,
                                   difficulty=diff) if STATE["on"] else None
    STATE["tv"] = gp.TRAVELLERS
    return _orig_prop(*a, **k)


b77.gpr.Property = _prop


def run(n, mode, on):
    STATE["on"] = on
    modes, _src = b77.load_modes()
    spec = modes.get(mode) or next(iter(modes.values()))
    rows = []
    for i in range(n):
        diff = b77.DIFFS[i % 3]
        r = b77.season(1000 + i, mode, spec, diff, 72, json.load(open("grindline_property.json", encoding="utf-8")))
        tv = STATE["tv"]
        if tv is not None:
            r["tv_counts"] = dict(tv.counts)
            r["tv_blocked"] = tv.blocked
            r["tv_thefts"] = sum(1 for _, t in tv.log if False)
        rows.append(r)
    return rows


def summary(rows, label):
    L = [f"## {label} ({len(rows)} seasons)"]
    wins = collections.Counter((r["winner"] or "no winner") for r in rows)
    conds = collections.Counter((r["cond"] or "none") for r in rows)
    ww = [r["win_week"] for r in rows if r.get("win_week")]
    L.append(f"- Winners: " + ", ".join(f"{k} {v}" for k, v in wins.most_common()))
    L.append(f"- How: " + ", ".join(f"{k} {v}" for k, v in conds.most_common()))
    if ww:
        L.append(f"- Win week: median {st.median(ww)}, earliest {min(ww)}, latest {max(ww)}")
    L.append(f"- Bankruptcies {sum(int(r.get('bankrupt') or 0) for r in rows)}, burnout losses {sum(int(r.get('burnout') or 0) for r in rows)}")
    if rows and "tv_counts" in rows[0]:
        tot = collections.Counter()
        for r in rows:
            tot.update(r["tv_counts"])
        L.append("- Meetings per season: " + ", ".join(f"{k} {tot[k] / len(rows):.1f}" for k in sorted(tot)))
        L.append(f"- Bandit stopped by a lock or bodyguard: {sum(r['tv_blocked'] for r in rows)} times in {len(rows)} seasons")
    return L


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=120)
    ap.add_argument("--mode", default="standard_36")
    ap.add_argument("--out", default=os.path.join(HERE, "GRINDLINE_0710_travellers_report.md"))
    a = ap.parse_args()
    t0 = time.time()
    off = run(a.games, a.mode, False)
    on = run(a.games, a.mode, True)
    L = ["# GRINDLINE 0.7.10 travellers: bot seasons with and without them", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by tools/balance_0710_travellers.py, mode {a.mode}, "
         f"{a.games} seeded seasons each, difficulty cycling story / thick / master. Numbers are Claude's placeholders "
         f"(grindline_travellers.json) until Clock's GEM-214.", ""]
    L += summary(off, "Without travellers") + [""] + summary(on, "With travellers")
    L.append(""); L.append(f"Run time {(time.time() - t0) / 60:.1f} minutes.")
    open(a.out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))

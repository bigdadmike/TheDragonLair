#!/usr/bin/env python3
"""GRINDLINE 0.7.11 bot seasons: improvements, the Weekly Draw, On the Brink and the Clinic Stay, against 0.7.10 rules.
Writes GRINDLINE_0711_balance_report.md. Uses tools/balance_077_sim.py's season() with travellers on."""
import json, os, statistics as st, sys, time
from collections import Counter
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tools"))
os.chdir(HERE)
import balance_0710_travellers as b10
import grindline_play as gp
import grindline_lottery as glt
b77 = b10.b77
PRS = []
_inner = b77.gpr.Property


def _prop(*a, **k):
    pr = _inner(*a, **k)
    if not STATE["new"]:
        pr.ext = None
    PRS.append(pr)
    seed = a[1] if len(a) > 1 else k.get("seed", 1)
    gp.LOTTERY = glt.Lottery(glt.load(HERE), seed, say=b77.QUIET, ask=lambda *x: "", auto=True) if STATE["new"] else None
    gp.BRINK_ON = STATE["new"]
    return pr


STATE = {"new": True}
b77.gpr.Property = _prop


def run(n, new):
    STATE["new"] = new
    b10.STATE["on"] = True
    modes, _ = b77.load_modes()
    spec = modes.get("standard_36")
    rows = []
    for i in range(n):
        diff = b77.DIFFS[i % 3]
        r = b77.season(2000 + i, "standard_36", spec, diff, 72, json.load(open("grindline_property.json", encoding="utf-8")))
        pr = PRS[-1]
        r["addons"] = sum(len(v) for v in (pr.ext.addons.values() if pr.ext else []))
        r["sig"] = dict(Counter(pr.ext.built.values())) if pr.ext else {}
        r["visits"] = sum(1 for _, l in pr.log if "stopped in" in l)
        lt = gp.LOTTERY
        r["lotto_wins"] = Counter(h["winner"] for h in (lt.history if lt else []) if h["winner"])
        r["lotto_paid"] = sum(h["pot"] for h in (lt.history if lt else []) if h["winner"])
        r["clinic"] = len([x for x in (gp.G076.clinic_log if gp.G076 else []) if x[2] == "clinic"])
        r["lost"] = len([x for x in (gp.G076.clinic_log if gp.G076 else []) if x[2] == "lost"])
        rows.append(r)
    return rows


def summary(rows, label):
    W = Counter(r.get("winner") or "no winner" for r in rows)
    wk = [r["win_week"] for r in rows if r.get("win_week")]
    L = [f"## {label} ({len(rows)} seasons)",
         "- Winners: " + ", ".join(f"{k} {v}" for k, v in W.most_common()),
         f"- Win week: median {st.median(wk) if wk else '-'}, earliest {min(wk) if wk else '-'}, latest {max(wk) if wk else '-'}",
         f"- Clinic stays {sum(r['clinic'] for r in rows)}, seasons lost to the Clinic {sum(r['lost'] for r in rows)}"]
    if any(r["addons"] for r in rows):
        sig = Counter()
        for r in rows:
            sig.update(r["sig"])
        lw = Counter()
        for r in rows:
            lw.update(r["lotto_wins"])
        L += [f"- Add-ons built per season {st.mean(r['addons'] for r in rows):.1f}; signature builds " +
              ", ".join(f"{k} {v}" for k, v in sig.most_common()) + f"; stop-in visits per season {st.mean(r['visits'] for r in rows):.1f}",
              f"- Weekly Draw: seats won {sum(lw.values())} times in {len(rows)} seasons, " +
              ", ".join(f"{k} {v}" for k, v in lw.most_common()) + f"; paid {st.mean(r['lotto_paid'] for r in rows):.0f} dollars a season"]
    return L


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 120
    t0 = time.time()
    old = run(n, False)
    new = run(n, True)
    out = ["# GRINDLINE 0.7.11 bot seasons: Make It Yours, the Weekly Draw, On the Brink, Clinic Stay", "",
           f"Generated {time.strftime('%Y-%m-%d %H:%M')} by tools/balance_0711.py, standard 36 weeks, {n} seasons each, "
           "difficulty cycling story / thick / master, travellers on in both. Numbers are Clock's GEM-217 and GEM-224.", ""]
    out += summary(old, "0.7.10 rules") + [""] + summary(new, "0.7.11 rules") + ["", f"Run time {(time.time() - t0) / 60:.1f} minutes."]
    open("GRINDLINE_0711_balance_report.md", "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out))

#!/usr/bin/env python3
"""GRINDLINE 0.7.7 bot balance sim (GEM-202 stretch, for Clock): balance_075_sim.py plus the 0.7.6/0.7.7 rules layer
(grindline076.install: role decks, grudges, GEM-182 numbers, difficulty promise, Endless wealth drag).

Runs seeded bot seasons per season length with everything on (Heart, shop, deck, Herald, 0.6.2 systems, squares,
property) and writes a Markdown report: win rates by role and difficulty, cash / Clout / net-worth curves, property
return on investment, runaway-leader checks, and game length.

    python tools/balance_075_sim.py [--games 200] [--modes standard,extended,endless] [--endless-cap 72]
                                    [--out GRINDLINE_075_balance_report.md] [--lots other_lots.json]

Season lengths come from the game's own mode data (no numbers in this file). Endless has no end of its own, so
the sim stops it at --endless-cap weeks and reports how many games were still open.
"""
import argparse
import collections
import contextlib
import io
import json
import os
import random
import statistics as st
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import grindline_play as gp            # noqa: E402
import grindline_heart as gh           # noqa: E402
import grindline_shop as gs            # noqa: E402
import grindline_deck as gd            # noqa: E402
import grindline_news as gn            # noqa: E402
import grindline_062_systems as g62    # noqa: E402
import grindline_squares as gsq        # noqa: E402
import grindline_property as gpr       # noqa: E402
import grindline_board as gb           # noqa: E402

PATHS = ["corporate", "tech", "trades", "healthcare", "creator", "finance", "hospitality", "entrepreneur"]
DIFFS = ["story", "thick", "master"]
QUIET = lambda *a, **k: None           # noqa: E731


def load_modes():
    """The game's season modes: a data file if the build has one, else the 0.6.2 table."""
    for fn in ("grindline_modes.json", "grindline_season_modes.json"):
        p = os.path.join(HERE, fn)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            modes = d.get("modes", d)
            if isinstance(modes, list):
                modes = {m.get("id") or m.get("key"): m for m in modes}
            return {k: v for k, v in modes.items() if isinstance(v, dict)}, fn
    return dict(g62.SEASON_MODES), "grindline_062_systems.SEASON_MODES"


def apply_mode(data, mode, spec, endless_cap):
    try:                                   # 0.7.4+: the game's own mode code (acts, deck act, Heart, Endless milestones)
        import grindline_modes as _gmo
        if _gmo.get(mode):
            m = _gmo.apply_mode(gp, data, mode)
            if _gmo.is_endless(m):
                data["meta"]["max_weeks"] = int(endless_cap)
            return int(data["meta"]["max_weeks"])
    except ImportError:
        pass
    weeks = spec.get("max_weeks", spec.get("weeks"))
    if weeks is None or int(weeks) > 500:
        weeks = endless_cap
    data["meta"]["max_weeks"] = int(weeks)
    if hasattr(gp, "apply_season_mode"):
        try:
            gp.apply_season_mode(data, mode)
            data["meta"]["max_weeks"] = min(int(data["meta"]["max_weeks"]), int(weeks))
            return int(data["meta"]["max_weeks"])
        except Exception:
            pass
    if "bankdiv" in spec:
        gp.TUNE["bankdiv"] = spec["bankdiv"]
    wc = data.get("win_conditions") or {}
    if "singularity_nw" in spec and "market_singularity" in wc:
        wc["market_singularity"]["net_worth"] = spec["singularity_nw"]
    if "corner_office_max_week" in spec and "corner_office" in wc:
        wc["corner_office"]["max_week"] = min(int(spec["corner_office_max_week"]), int(weeks))
    if data["meta"].get("rules_060") and spec.get("tier_open_week"):
        data["meta"]["rules_060"]["tier_open_week"] = dict(spec["tier_open_week"])
    return int(weeks)


def season(seed, mode, spec, diff, endless_cap, lots_doc):
    data = gp.load_data()
    gp.PLAY.clear()
    gp.PLAY.update({"on": True, "auto": True, "path": PATHS[seed % 8], "dice": "system", "log": [], "win": None,
                    "start_bonus": {"story": 400, "thick": 0, "master": -200}[diff], "week_events": {},
                    "week_events_by_week": {}})
    gp.PLAY["gear_names"] = {g["id"]: g["name"] for g in data["gear"]}
    gp.TUNE.clear()
    gp.HEART = gh.Heart(gh.load(), seed, diff, say=QUIET, ask=lambda *a: "", auto=True, temper=["grinder", "balanced", "heart"][seed % 3])
    gp.SHOP = gs.Shop(json.load(open("grindline_shop.json", encoding="utf-8")), seed, say=QUIET, ask=lambda *a: "", auto=True)
    gp.DECK = gd.Deck(json.load(open("grindline_deck.json", encoding="utf-8")), data, seed, say=QUIET, ask=lambda *a: "", auto=True)
    gp.apply_deck_tuning(data, diff)
    gp.apply_060_rules(data, on=True)
    gp.NEWS = gn.NewsEngine(gn.load_herald(HERE), None, seed, enabled=True, say=QUIET, ask=lambda *a: "", auto=True)
    sm = spec.get("sys_mode") or (mode if mode in g62.SEASON_MODES else "standard")
    gp.SYS062 = g62.Systems062(seed=seed, enabled=True, season_mode=sm, say=QUIET, ask=lambda *a: "", auto=True)
    gp.DESK = None
    gp.SQUARES = gsq.Squares(gsq.load(HERE), seed, say=QUIET, ask=lambda *a: "", auto=True, difficulty=diff)
    gp.PROPERTY = gpr.Property(json.loads(json.dumps(lots_doc)), seed, say=QUIET, ask=QUIET, auto=True, difficulty=diff)
    import grindline_board as _gbs
    gp.SHORTCUT_RULE = _gbs.shortcut_rule(HERE)          # Clock GEM-191, as in a real game
    gp.SC_RNG = random.Random(seed * 733 + 5)
    weeks = apply_mode(data, mode, spec, endless_cap)
    import grindline076 as _g76
    gp.G076 = _g76.install(gp, data=data, here=HERE, seed=seed, diff=diff, auto=True, say=QUIET, ask=lambda *a: "")
    curves = collections.defaultdict(dict)        # week -> seat -> (cash, clout, nw, prop)
    orig_close = gp.ticker_close

    def _close(week, players, d, prices, dbi, swing, _o=orig_close):
        for q in players:
            try:
                m = q.meters(d, prices, dbi)
                nw = q.net_worth(prices, dbi)
            except Exception:
                m, nw = {"clout": 0}, q.cash
            curves[week][q.name] = (q.cash, m.get("clout", 0), nw, gp.PROPERTY.seat_value(q))
        gp.PLAY["_players"] = players
        return _o(week, players, d, prices, dbi, swing)
    gp.ticker_close = _close
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            res = gp.run_season(data, gp.parse_layers("all"), random.Random(seed))
    finally:
        gp.ticker_close = orig_close
    pr = gp.PROPERTY
    players = gp.PLAY.get("_players") or []
    me = gp.PLAY.get("me")
    first_buy = None
    for wk, line in pr.log:
        if " bought " in line:
            first_buy = line.split(" bought ")[0].replace("You", getattr(me, "name", "You"))
            break
    roi = {}
    for q in players:
        led = pr.L(q)
        if led["bought"] > 0:
            gain = led["rent_in"] + led["sold"] + pr.seat_value(q) - led["bought"] - led["bills"] - led["repairs"]
            roi[q.name] = gain / led["bought"]
    winner, cond, win_week = res.get("winner"), res.get("win_cond"), res.get("win_week")
    try:                                   # Endless: wins become milestones; count the first one
        import grindline_modes as _gmo
        ms = list((_gmo.ACTIVE or {}).get("milestones") or [])
        if not winner and ms and _gmo.is_endless(_gmo.ACTIVE.get("mode") or {}):
            winner, cond, win_week = ms[0][0], f"{ms[0][1]} (first milestone)", ms[0][2]
    except ImportError:
        pass
    out = dict(seed=seed, mode=mode, diff=diff, weeks=weeks, winner=winner, cond=cond,
               win_week=win_week, human=getattr(me, "name", "You"), human_path=getattr(me, "path_id", "?"),
               paths={q.name: q.path_id for q in players}, curves=dict(curves), roi=roi, first_buy=first_buy,
               lots_end=len(pr.owner), bankrupt=res.get("bankruptcies"), burnout=res.get("burnout_losses"),
               played=max(curves) if curves else 0)
    return out


def pct(n, d):
    return f"{(100.0 * n / d):.0f}%" if d else "-"


def report(rows, modes_src, args, secs):
    L = []
    L.append("# GRINDLINE 0.7.5 bot balance report")
    L.append("")
    L.append(f"Generated by tools/balance_075_sim.py ({time.strftime('%Y-%m-%d %H:%M')}), {len(rows)} bot seasons "
             f"in {secs / 60:.1f} minutes. Board: {gb.BOARD.size} squares. Season lengths from {modes_src}. "
             f"Property file: {args.lots or 'grindline_property.json'}. Every seat is a bot (the human seat on autopilot); "
             f"difficulty cycles Story / Thick / Master, the human seat's role cycles the 8 paths.")
    L.append("")
    L.append("These are measurements, not rulings: Clock sets targets in GEM-178 / GEM-182 and reruns this with new numbers.")
    for mode in sorted({r["mode"] for r in rows}, key=lambda m: next((i for i, k in enumerate(("standard", "extended", "endless", "classic")) if m.startswith(k)), 9)):
        R = [r for r in rows if r["mode"] == mode]
        n = len(R)
        weeks = R[0]["weeks"]
        L.append("")
        L.append(f"## {mode} ({weeks} weeks{' cap; a win here is the first milestone' if mode.startswith('endless') else ''}, {n} games)")
        won = [r for r in R if r["winner"]]
        ww = sorted(r["win_week"] for r in won if r["win_week"])
        L.append("")
        L.append("### Game length")
        if ww:
            q = lambda f: ww[min(len(ww) - 1, int(f * len(ww)))]   # noqa: E731
            L.append(f"- Won before the end: {pct(len(won), n)}; win week median {q(0.5)} (p25 {q(0.25)}, p75 {q(0.75)}, earliest {ww[0]}).")
        else:
            L.append("- No game was won before the end.")
        conds = collections.Counter(r["cond"] for r in R if r["cond"])
        L.append("- How games were won: " + (", ".join(f"{k} {pct(v, n)}" for k, v in conds.most_common()) or "none"))
        L.append(f"- Average weeks played: {st.mean(r['played'] for r in R):.1f}.")
        L.append("")
        L.append("### Who wins")
        seat_w = collections.Counter(r["winner"] or "no winner" for r in R)
        L.append("- By seat: " + ", ".join(f"{k} {pct(v, n)}" for k, v in seat_w.most_common()))
        path_w = collections.Counter()
        path_n = collections.Counter()
        for r in R:
            for nm, pth in r["paths"].items():
                path_n[pth] += 1
                if r["winner"] == nm:
                    path_w[pth] += 1
        L.append("- By role (wins / seats played): " + ", ".join(
            f"{p} {pct(path_w[p], path_n[p])}" for p in sorted(path_n, key=lambda x: -path_w[x] / max(1, path_n[x]))))
        L.append("- Human seat (autopilot) by difficulty: " + ", ".join(
            f"{d} {pct(sum(1 for r in R if r['diff'] == d and r['winner'] == r['human']), sum(1 for r in R if r['diff'] == d))}"
            for d in DIFFS))
        L.append("")
        L.append("### Curves (mean over all seats)")
        L.append("")
        L.append("| week | cash | Clout | net worth | property value |")
        L.append("|---|---|---|---|---|")
        step = 6
        for w in range(step, weeks + 1, step):
            vals = [v for r in R for v in (r["curves"].get(w) or {}).values()]
            if not vals:
                continue
            L.append(f"| {w} | ${st.mean(v[0] for v in vals):,.0f} | {st.mean(v[1] for v in vals):.0f} | "
                     f"${st.mean(v[2] for v in vals):,.0f} | ${st.mean(v[3] for v in vals):,.0f} |")
        L.append("")
        L.append("### Property")
        rois = [x for r in R for x in r["roi"].values()]
        buyers = sum(len(r["roi"]) for r in R)
        seats = sum(len(r["paths"]) for r in R)
        L.append(f"- Seats that bought property: {pct(buyers, seats)}; lots owned at the end: {st.mean(r['lots_end'] for r in R):.1f} of {len(gpr.load(HERE)['lots']) if not args.lots else '?'}.")
        if rois:
            rs = sorted(rois)
            L.append(f"- Return on what a seat paid in (rent + tenants + sales + value at the end - price - builds - bills - repairs): "
                     f"median {rs[len(rs) // 2] * 100:+.0f}%, p25 {rs[len(rs) // 4] * 100:+.0f}%, p75 {rs[3 * len(rs) // 4] * 100:+.0f}%; "
                     f"lost money: {pct(sum(1 for x in rs if x < 0), len(rs))}.")
        fb = [r for r in R if r["first_buy"]]
        if fb:
            L.append(f"- The first seat to buy property won {pct(sum(1 for r in fb if r['first_buy'] == r['winner']), len(fb))} "
                     f"of the games it was in (one seat in {len(R[0]['paths'])} would win ~{100 // max(1, len(R[0]['paths']))}% by chance).")
        L.append("")
        L.append("### Runaway leader")
        mid = weeks // 2
        led = [r for r in R if r["curves"].get(mid)]
        if led:
            hits = 0
            gaps = []
            for r in led:
                c = r["curves"][mid]
                top = max(c, key=lambda k: c[k][2])
                hits += (r["winner"] == top)
                end = r["curves"][max(r["curves"])]
                nws = sorted((v[2] for v in end.values()), reverse=True)
                if len(nws) > 1 and nws[0] > 0:
                    gaps.append((nws[0] - nws[1]) / nws[0])
            L.append(f"- The net-worth leader at week {mid} went on to win {pct(hits, len(led))} of games.")
            if gaps:
                L.append(f"- Final gap between 1st and 2nd net worth: median {st.median(gaps) * 100:.0f}% of the leader's.")
        L.append(f"- Bankruptcies a game: {st.mean((r['bankrupt'] or 0) for r in R):.2f}; burnout losses a game: {st.mean((r['burnout'] or 0) for r in R):.2f}.")
    L.append("")
    L.append("## Rerun")
    L.append(f"`python tools/balance_075_sim.py --games {args.games} --modes {args.modes}` from the Grindline folder. "
             "Point --lots at a different property file to compare numbers.")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=200)
    ap.add_argument("--modes", default="standard,extended,endless")
    ap.add_argument("--endless-cap", type=int, default=72)
    ap.add_argument("--out", default=os.path.join(HERE, "GRINDLINE_077_balance_report.md"))
    ap.add_argument("--lots", default=None)
    ap.add_argument("--json", default=None)
    args = ap.parse_args()
    modes, src = load_modes()
    lots_doc = json.load(open(args.lots, encoding="utf-8")) if args.lots else gpr.load(HERE)
    rows = []
    t0 = time.time()
    for mode in args.modes.split(","):
        spec = modes.get(mode)
        if spec is None:
            print(f"skip mode {mode}: not in {src}")
            continue
        for k in range(args.games):
            seed = 1000 + k
            rows.append(season(seed, mode, spec, DIFFS[k % 3], args.endless_cap, lots_doc))
            if (k + 1) % 25 == 0:
                print(f"{mode}: {k + 1}/{args.games}", flush=True)
    txt = report(rows, src, args, time.time() - t0)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(txt)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump([{k: v for k, v in r.items() if k != "curves"} for r in rows], f, indent=0, default=str)
    print(txt)


if __name__ == "__main__":
    main()

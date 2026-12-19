"""GRINDLINE Heart bot (NetRunner): N autopilot seasons with the Heart on, measured against Gandor's targets.
Shorthand journal per season: seed | path | diff | dream stage | kept/broken | closeness | money band | SHAPE | winner.
Usage: python tools/bot_heart.py N [story|thick|master] [noshop] [classic] [nonews] [legacy]
0.6.0 (Anvil): the Herald and GEM-20 rules are on by default; nonews turns the Herald off, legacy runs 0.5.3's
rules (no Herald, no GEM-20). The summary adds the win-week spread and rival win shares."""
import collections, contextlib, io, os, random, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import grindline_play as gp
import grindline_heart as gh
import grindline_shop as gs, json
SHOPDATA = json.load(open(os.path.join(HERE, "grindline_shop.json"), encoding="utf-8"))
USE_SHOP = "noshop" not in sys.argv
USE_DECK = "classic" not in sys.argv
import grindline_deck as gd
import grindline_news as gn
HERALD = gn.load_herald(HERE)
USE_NEWS = "nonews" not in sys.argv and "legacy" not in sys.argv
LEGACY = "legacy" in sys.argv
DECKDATA = json.load(open(os.path.join(HERE, "grindline_deck.json"), encoding="utf-8"))

PATHS = ["corporate", "tech", "trades", "healthcare", "creator", "finance", "hospitality", "entrepreneur"]


def season(seed, diff):
    data = gp.load_data()
    gp.PLAY.update({"on": True, "auto": True, "path": PATHS[seed % 8], "dice": "system", "log": [], "win": None,
                    "start_bonus": {"story": 400, "thick": 0, "master": -150}[diff]})
    gp.PLAY["gear_names"] = {g["id"]: g["name"] for g in data["gear"]}
    temper = ["grinder", "balanced", "heart"][seed % 3]
    gp.HEART = gh.Heart(gh.load(), seed, diff, say=lambda *a: None, ask=lambda *a: "", auto=True, temper=temper)
    gp.SHOP = gs.Shop(SHOPDATA, seed, say=lambda *a: None, ask=lambda *a: "", auto=True) if USE_SHOP else None
    gp.DECK = gd.Deck(DECKDATA, data, seed, say=lambda *a: None, ask=lambda *a: "", auto=True) if USE_DECK else None
    gp.TUNE.clear()
    if USE_DECK:
        gp.apply_deck_tuning(data, diff)
    gp.apply_060_rules(data, on=not LEGACY)
    gp.NEWS = gn.NewsEngine(HERALD, None, seed, enabled=USE_NEWS, say=lambda *a: None, ask=lambda *a: "", auto=True)
    with contextlib.redirect_stdout(io.StringIO()):
        res = gp.run_season(data, gp.parse_layers("all"), random.Random(seed))
    h, me = gp.HEART, gp.PLAY["me"]
    nw = me.net_worth(gp.PLAY["prices"], gp.PLAY["deeds_by_id"])
    with contextlib.redirect_stdout(io.StringIO()):
        shape = h.ending(nw)
    hours_kept = sum(p["hours"] for p in h.kept)
    weeks = res["win_week"] or 24
    return dict(seed=seed, temper=temper, path=me.path_id, shape=shape, ms=h.milestone, kept=len(h.kept), broken=len(h.broken),
                close=sum(h.close.values()), nw=nw, winner=res["winner"] or "-", hpw=hours_kept / weeks, weeks=weeks,
                bought=len(gp.SHOP.log) if gp.SHOP else 0, won=bool(res["winner"]),
                counters=len(gp.NEWS.player_counters(me)) if gp.NEWS else 0)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    diff = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] in ("story", "thick", "master") else "thick"
    shapes, rows = collections.Counter(), []
    for s in range(1, n + 1):
        r = season(s, diff)
        rows.append(r)
        shapes[r["shape"]] += 1
        print(f"{r['seed']:>4} {r['temper'][:5]:5} {r['path'][:5]:5} ms{r['ms']} k{r['kept']:>2}/b{r['broken']:>2} cl{r['close']:+3d} nw{r['nw']:>8,.0f} {r['shape'][:22]:22} win:{r['winner'][:6]} wk{r['weeks']}")
    for t in ("grinder", "balanced", "heart"):
        sub = [r for r in rows if r["temper"] == t]
        c = collections.Counter(r["shape"] for r in sub)
        print(f"# {t:8}: kept {sum(r['kept'] for r in sub) / len(sub):.1f} broken {sum(r['broken'] for r in sub) / len(sub):.1f}, closeness {sum(r['close'] for r in sub) / len(sub):+.1f}, " + ", ".join(f"{k} {v * 100 // len(sub)}%" for k, v in c.most_common(4)))
    print("# shapes: " + ", ".join(f"{k} {v * 100 / n:.0f}%" for k, v in shapes.most_common()))
    print(f"# kept {sum(r['kept'] for r in rows) / n:.1f} broken {sum(r['broken'] for r in rows) / n:.1f} a season; "
          f"hours/week on kept promises {sum(r['hpw'] for r in rows) / n:.2f}; dream done {sum(1 for r in rows if r['ms'] == 3) * 100 / n:.0f}%; "
          f"human wins {sum(1 for r in rows if r['winner'] == 'You') * 100 / n:.0f}%; shop buys {sum(r['bought'] for r in rows) / n:.1f} a season; "
          f"winners " + ", ".join(f"{k} {v * 100 / n:.1f}%" for k, v in collections.Counter(r['winner'] for r in rows).most_common()))
    ww = sorted(r["weeks"] for r in rows if r["won"])
    if ww:
        q = lambda f: ww[min(len(ww) - 1, int(f * len(ww)))]
        hist = collections.Counter(ww)
        print(f"# win weeks ({len(ww)}/{n} seasons won): min {ww[0]} p25 {q(0.25)} median {q(0.5)} p75 {q(0.75)} max {ww[-1]}; "
              f"before wk13 {sum(1 for w in ww if w < 13) * 100 / n:.1f}%; no winner {(n - len(ww)) * 100 / n:.1f}%")
        print("# win-week histogram: " + " ".join(f"w{w}:{hist[w]}" for w in sorted(hist)))
    print(f"# mode: news={'on' if USE_NEWS else 'off'} gem20={'off' if LEGACY else 'on'}; human counters bought {sum(r['counters'] for r in rows) / n:.2f} a season")


if __name__ == "__main__":
    main()

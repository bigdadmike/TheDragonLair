"""GRINDLINE parity check without a window (Anvil, 0.6.0).

Sets the engine up exactly as grindline3d.py's engine_worker() does in --bot mode (same seed streams, same
Heart/Shop/Deck/voice wiring, same difficulty tuning) and prints the week-N standings table in the 3D format,
so a seat without OpenGL can compare builds. The 3D --bot 4 run is still the reference.

Usage: python tools/parity_week4.py [--seed N] [--weeks 4] [--difficulty thick] [--path corporate]
                                    [--no-news] [--legacy-053] [--full]
  --full  run the whole season and print the result line too.
"""
import argparse, contextlib, io, json, os, random, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import grindline_play as gp


def fmt(week, players, data, prices, deeds_by_id):
    lines = [f"WEEK {week} STANDINGS | {'Seat':<11}{'T':>2}{'Bnk':>4}{'Clt':>4}{'Crd':>4}{'Joy':>4}{'Cash':>8}"]
    for p in players:
        m = p.meters(data, prices, deeds_by_id)
        nm = ("You" if getattr(p, "human", False) else p.name.split()[0])[:11]
        lines.append(f"{nm:<11}{p.tier:>2}{m['bankroll']:>4}{m['clout']:>4}{m['credentials']:>4}{m['joy']:>4}{p.cash:>8,.0f}")
    return lines


class Stop(Exception):
    pass


def run(seed=1, weeks=4, diff="thick", path="corporate", no_news=False, legacy=False, full=False, legacy_061=False):
    data = gp.load_data()
    layers = gp.parse_layers("all")
    gp.PLAY.update({"on": True, "auto": True, "path": path, "dice": "system",
                    "start_bonus": {"story": 400, "thick": 0, "master": -150}.get(diff, 0),
                    "me": None, "log": [], "events": [], "snap": {}, "win": None})
    gp.PLAY["gear_names"] = {g["id"]: g["name"] for g in data["gear"]}
    quiet = lambda *a, **k: None
    try:
        gp.VOICE = json.load(open(os.path.join(HERE, "grindline_voice.json"), encoding="utf-8"))
    except OSError:
        gp.VOICE = {}
    gp.VRNG = random.Random(seed * 31 + 7)
    for attr in ("VUSED", "SEEN", "VHD_USED"):
        if isinstance(getattr(gp, attr, None), set):
            getattr(gp, attr).clear()
    import grindline_heart as gh, grindline_shop as gs, grindline_deck as gd
    gp.HEART = gh.Heart(gh.load(os.path.join(HERE, "grindline_heart.json")), seed, diff, say=quiet, ask=lambda *a: "", auto=True)
    _use062 = not (legacy or legacy_061)
    import grindline_board as _gb075
    _gb075.set_board(_gb075.Board() if not _use062 else _gb075.load(HERE))   # 0.7.5: legacy rules keep the classic 28-square road
    gp.SHOP = gs.Shop(json.load(open(os.path.join(HERE, "grindline_shop.json"), encoding="utf-8")), seed, say=quiet, ask=lambda *a: "", auto=True, use_062=_use062)
    gp.TUNE.clear()
    gp.DECK = gd.Deck(json.load(open(os.path.join(HERE, "grindline_deck.json"), encoding="utf-8")), data, seed, say=quiet, ask=lambda *a: "", auto=True, use_062=_use062)
    import grindline_062_systems as gsys
    gp.SYS062 = gsys.Systems062(seed=seed, enabled=_use062, say=quiet, ask=lambda *a: "", auto=True)
    gp.apply_deck_tuning(data, diff)
    vhd = json.load(open(os.path.join(HERE, "grindline_voice_hd.json"), encoding="utf-8"))
    gp.HEART.V = vhd
    gp.DECK.V = vhd
    if hasattr(gp, "apply_060_rules"):
        import grindline_news as gn
        gp.apply_060_rules(data, on=not legacy)
        gp.NEWS = gn.NewsEngine(gn.load_herald(HERE), None, seed, enabled=not (no_news or legacy), say=quiet, ask=lambda *a: "", auto=True)
    out = {}

    def tclose(week, players, d_obj, prices, deeds_by_id, market_swing):
        if week == weeks:
            out["lines"] = fmt(week, players, d_obj, prices, deeds_by_id)
            if not full:
                raise Stop()
    gp.ticker_open = lambda week, d: None
    gp.ticker_close = tclose
    gp.say = quiet
    res = None
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            res = gp.run_season(data, layers, random.Random(seed))
        except Stop:
            pass
    return out.get("lines", []), res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--weeks", type=int, default=4)
    ap.add_argument("--difficulty", default="thick")
    ap.add_argument("--path", default="corporate")
    ap.add_argument("--no-news", action="store_true")
    ap.add_argument("--legacy-053", action="store_true")
    ap.add_argument("--legacy-061", action="store_true")
    ap.add_argument("--full", action="store_true")
    a = ap.parse_args()
    lines, res = run(a.seed, a.weeks, a.difficulty, a.path, a.no_news, a.legacy_053, a.full, legacy_061=a.legacy_061)
    print("\n".join(lines))
    if res:
        print(f"RESULT: winner={res['winner']} via={res['win_cond']} week={res['win_week']}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""0.7.18: the roads through Six O'Clock, and the weeks after a win. python3 tools/bots_roads_0718.py [seasons] [mode]"""
import multiprocessing as mp, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]
S, V, W, P = "ms_02_two_more_hours", "ms_08_the_vote", "ms_04_what_did_you_do_with_it", "ms_05_page_nine"
ROADS = {"signs, keeps the hours": {S: "Sign", W: "Say work", P: "Pay for her cab", V: "Ring it at six"},
         "signs, gives them back": {S: "Sign", W: "Give Sam one evening a week", P: "Give your hours back", V: "Ring it at six"},
         "never signs, drives Ruth": {S: "Not yet", W: "Say work", P: "Drive her yourself", V: "Ring it at six"},
         "never signs, pays the cab": {S: "Not yet", W: "Say work", P: "Pay for her cab", V: "Ring it at six"},
         "never signs, says nothing": {S: "Not yet", W: "Say work", P: "Say nothing", V: "Let Dawnwick have the bell"}}


def one(a):
    import bots_0717 as B
    road, style, mode, seed = a
    gp = B.load_engine(ROOT) or sys.modules["grindline_play"]
    kept = {}
    r = B.season(seed, style, "thick", mode, folder=ROOT, road=ROADS[road], finish=True)
    f = gp.PLAY.get("finishing")
    return road, style, r["winner"] == "You", r["winner"] is None, None if not f else (f["last"] - f["week"], f["you"], bool(f["got"]))


if __name__ == "__main__":
    n, mode = int(sys.argv[1]) if len(sys.argv) > 1 else 100, sys.argv[2] if len(sys.argv) > 2 else "standard_36"
    jobs = [(rd, st, mode, 3000 + i) for rd in ROADS for st in ("careful", "casual") for i in range(n)]
    with mp.Pool(4) as pool:
        out = pool.map(one, jobs, chunksize=4)
    print(f"{mode}, Thick, {n} seasons a cell, Finish My Season always taken\n| road | player | wins % | no winner % | lost, weeks left | got there too % |\n|---|---|---|---|---|---|")
    for rd in ROADS:
        for st in ("careful", "casual"):
            x = [o for o in out if o[:2] == (rd, st)]
            l = [o[4] for o in x if o[4] and not o[4][1]]
            print(f"| {rd} | {st} | {100 * sum(o[2] for o in x) // n} | {100 * sum(o[3] for o in x) // n} | {sum(q[0] for q in l) / max(1, len(l)):.1f} | {100 * sum(q[2] for q in l) // max(1, len(l))} |")

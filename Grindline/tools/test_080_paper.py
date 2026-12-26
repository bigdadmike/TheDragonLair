#!/usr/bin/env python3
"""0.8.0 step 2: Monday's paper agrees with the prices, a red or a boom week has the front page, and a kept promise says its own line."""
import collections
import os
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
import bots_0717 as B  # noqa: E402
import grindline_play as gp  # noqa: E402
import grindline_paper080 as P  # noqa: E402
import grindline_news as N  # noqa: E402
import grindline_heart as H  # noqa: E402

BAD = 0


def ok(what, good, more=""):
    global BAD
    print(("ok    " if good else "FAIL  ") + what + (f"   [{more}]" if more and not good else ""))
    BAD += not good


seen, wrong, front, tips, quips, kept = collections.Counter(), [], collections.Counter(), collections.Counter(), collections.Counter(), collections.defaultdict(set)
samples, pages, alive = {}, set(), []
settle0, after0, quip0, kept0 = P.Paper.settle, P.Paper.after_prices, P.Paper.quip, H.HeartEngine._kept_line if hasattr(H, "HeartEngine") else None
HC = next(c for c in vars(H).values() if isinstance(c, type) and hasattr(c, "_kept_line"))
kept0 = HC._kept_line


def settle(self, week, fresh, prices):
    old = [en["item"] for en in fresh]
    before = dict(prices)
    settle0(self, week, fresh, prices)
    if prices != before:
        wrong.append(("a price moved", week))
    for a, en in zip(old, fresh):
        b = en["item"]
        if self.about(a) is None:
            continue
        fits = self.agrees(a, prices)
        seen[(a["id"], "same" if fits else "other")] += 1
        samples.setdefault((a["id"], fits), (b["headline"], b["dek"], b["tooltip"], b["roz_ticker_line"]))
        if a["id"] in self.w["when_prices_went_the_other_way"] and (b["dek"] == a["dek"]) != fits:
            wrong.append((a["id"], week, "words"))
        if b["effect"] != a["effect"] or b["id"] != a["id"]:
            wrong.append((a["id"], week, "effect"))
        if "The story: " not in b["tooltip"] or "The whole week: " not in b["tooltip"]:
            wrong.append((a["id"], week, b["tooltip"]))


def after(self, week, players, prices):
    n = len(self.gp.NEWS.active)
    after0(self, week, players, prices)
    if len(self.gp.NEWS.active) > n:
        x = self.gp.NEWS.active[-1]["item"]
        front[x["headline"]] += 1
        if (id(self), x["headline"]) in pages:
            wrong.append(("printed twice", x["headline"]))
        pages.add((id(self), x["headline"]))
        alive.append(self)
        up, down = self.counts(prices)
        if ("red" in x["id"] and down < 6) or ("boom" in x["id"] and up < 6):
            wrong.append((x["id"], week, up, down))
    elif self.mk.swing in (1, 12):
        front["another market story had the page"] += 1


def quip(self, prices):
    q = quip0(self, prices)
    up, down = self.counts(prices)
    quips[q] += 1
    if (q in ("crash", "dip") and up >= down) or (q in ("bull", "boom") and down >= up):
        wrong.append((q, up, down))
    return q


def kline(self, pc, line):
    x = kept0(self, pc, line)
    kept[pc.get("_base")].add(x)
    return x


P.Paper.settle, P.Paper.after_prices, P.Paper.quip, HC._kept_line = settle, after, quip, kline
for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else 24):
    B.season(seed=4000 + i, style="careful", mode="standard_36", folder=HERE)
    for line in [en["item"]["headline"] for en in gp.NEWS.active]:
        assert line
ok("every story's words fit what the prices did, and nothing moved", not wrong, str(wrong[:4]))
ok("both kinds came up", {k[1] for k in seen} == {"same", "other"}, str(seen))
ok("a red or a boom week without a market story has the front page", sum(v for k, v in front.items() if not k.startswith("another")) > 0, str(front))
mids = [k for k, v in kept.items() if any("mid-song" in x for x in v)]
if kept:
    ok("Robin waves mid-song at the recital only", mids in ([], ["pr_kid_recital"]), str(mids))
B.season(seed=4000, style="careful", mode="standard_36", folder=HERE, rules="0718")
ok("a season of 0.7.18 keeps its own paper", gp.R17.get("paper") is None)

# the spoken lines, one promise at a time
B.season(seed=4001, style="careful", mode="standard_36", folder=HERE)
hv = __import__("json").load(open(os.path.join(HERE, "grindline_voice_hd.json"), encoding="utf-8"))["promise_kept"]
own = gp.R17.get("paper").w["a_kept_promise"]
ok("every line number is there", all(i < len(hv[w]) for b, ns in own["own"].items() for w in [{"pr_sam": "partner", "pr_kid": "kid", "pr_fri": "friend", "pr_par": "parent", "pr_men": "mentor"}[b[:6]]] for i in ns))
if "-v" in sys.argv:
    for k, v in sorted(samples.items()):
        print(k, *v, sep="\n     ")
    print(seen, front, quips, dict(kept), sep="\n")
print("ALL PASS" if not BAD else f"{BAD} FAILED")
sys.exit(1 if BAD else 0)

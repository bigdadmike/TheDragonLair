#!/usr/bin/env python3
"""0.8.1: two to four people at one computer. No window needed. Bots sit in the people's chairs and answer every question."""
import json, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE); sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
import bots_0717 as B
import grindline_play as gp
import grindline_table081 as T
bad = []


def ok(what, cond):
    print("ok  " if cond else "FAIL", what)
    if not cond:
        bad.append(what)


# --- whole seasons, everybody answering for themselves
seen = {"two_sit": 0, "wrong": 0, "pass": [], "titles": set(), "human": 0}
plain = gp.set_menu


def watch(m):
    plain(m)
    t = gp.PLAY.get("table")
    m = gp.PLAY.get("menu")
    if t is None or m is None:
        return
    sit = [p for p in t.people() if p.human]
    seen["two_sit"] += len(sit) > 1 and not t.all
    if m.get("id") == "pass_mouse":
        seen["pass"].append((gp.PLAY["week"], m["title"]))
    elif sit and gp.PLAY["me"] is not sit[0]:
        seen["wrong"] += 1
    if t.now is not None and t.now is not t.turn_of and m.get("id") in ("role_draft", "career_offer", "feat_pick"):
        seen["titles"].add(str(m.get("title")).split(":")[0])


gp.set_menu = watch
a = B.season(11, "careful", "thick", "classic_24", people=3, build="ordinary")
who = [p["name"] for p in a["persons"]]
ok("three people and one rival fill the four chairs", [p.name for p in gp.PLAY["players"]][:1] == ["Tanner Vance"] and len(gp.PLAY["players"]) == 4 and who == ["Casey", "Sam Reed", "Robin"])
ok("everybody has a family, a dream, a job and a 401k of their own", all(p["promises"] > 3 and p["k401"] > 0 and p["asked"] > 100 for p in a["persons"]) and len({id(s.heart) for s in gp.PLAY["table"].seats}) == 3)
ok("no window comes that a player can't answer", not any(p["unknown"] for p in a["persons"]))
ok("only one person sits at a time, and every window is theirs", seen["two_sit"] == 0 and seen["wrong"] == 0)
wk1 = [t for w, t in seen["pass"] if w == 1]
ok("the mouse goes round once a week, by name", wk1 == [f"Pass the mouse to {n}" for n in who] and len(seen["pass"]) >= 3 * (a["week"] - 1))
ok("on Sunday a window says whose it is", seen["titles"] and seen["titles"] <= {"Casey", "Sam", "Robin"})
b = B.season(11, "careful", "thick", "classic_24", people=3, build="ordinary")
ok("the same answers give the same season, so a save can be played back", {k: v for k, v in a.items() if k != "persons"} == {k: v for k, v in b.items() if k != "persons"} and a["persons"] == b["persons"])
gp.set_menu = plain
c = B.season(5, "careful", "story", "classic_24", people=2, rivals=False)
ok("two people alone: no rival anywhere", [p.name for p in gp.PLAY["players"]] == ["Casey", "Sam Reed"] and c["week"])
d = B.season(3, "casual", "master", "standard_36", people=4)
ok("four people: no chair left for a rival", len(gp.PLAY["players"]) == 4 and all(p.person for p in gp.PLAY["players"]))
e = B.season(5, "careful", "thick", "classic_24")
ok("one person: no table, and nobody passes anything", gp.PLAY["table"] is None and "persons" not in e)

# --- names, seeds, chairs
ok("two people with one name can be told apart", len(set(T.clean_names(["Sam", "Sam", ""], ["Tanner Vance"]))) == 3)
ok("the first person is dealt what one player alone is dealt", T.seed_for(4242, 0) == 4242 and len({T.seed_for(4242, i) for i in range(4)}) == 4)


class _H:
    names = {"sam": "Sam", "robin": "Robin"}


t = T.Table.__new__(T.Table)
t.seats = [type("S", (), {"name": n})() for n in ("Casey", "Sam Reed")]
h = _H(); h.names = dict(_H.names)
t._family_names(h)
ok("nobody's partner has the name of the person in the next chair", h.names["sam"] != "Sam" and h.names["robin"] == "Robin")
sys.modules.pop("grindline_ui081", None)
src = open("grindline_ui081.py", encoding="utf-8").read()
ns = {}
exec(src[src.index("CHAIRS = "):src.index("RGB = ")] + src[src.index("def _free("):src.index("def _stores(")], ns)
tb = lambda *n: type("T", (), {"seats": [type("S", (), {"name": q})() for q in n]})()
ok("the list of players has no gap", ns["plan"](tb("A", "B"), ["A", "B"]) == {"A": "You", "B": "Tanner Vance"}
   and set(ns["plan"](tb("A", "B"), ["Tanner Vance", "Sloane Mercer", "A", "B"]).values()) == set(ns["CHAIRS"]))

# --- the welcome: a second person, and the same people again
import grindline_welcome072 as wf, grindline_welcome080 as w8
data = gp.load_data(os.path.join(HERE, "grindline_data.json"))
deck = json.load(open("grindline_deck.json", encoding="utf-8"))
mk = lambda s, **k: w8.Welcome(wf.WelcomeFlow(data, deck, seed=s, default_path="corporate", default_diff="thick"), data, s, people=2, **k)
p1 = mk(7)
p2 = mk(1016, nth=1, taken={p1.p["character"]})
ok("the second person skips the questions that are settled, and can't take a face that is taken", p2.order()[0] == "you" and "dice" not in p2.order() and p2.p["character"] != p1.p["character"])
p1.p.update(name="Casey", path="tech", ranks=dict(p1.doc["starter_packs"]["tech"]), feats=[f["id"] for f in p1.doc["feats"] if f["id"] not in p1.grey()][:2], gear="sg_travel_mug")
p1.p["job"] = p1.jobs("tech")[0]["id"]
again = mk(99)
again.recall(p1.p)
ok("the same people again: name, career and skills stay, the cards and the dream are dealt fresh", again.p["name"] == "Casey" and again.p["path"] == "tech" and again.page == "bag" and again.p["dream"] == "")

# --- the last page
import grindline_finale_page as fp
said = []
im = fp.paint(dict(week=20, weeks=24, district="Southside", shape="The Grind", shape_line="x", people=[], winner="Sam Reed", win_how="y", you_won=True, reader="Sam", worth=1200, worth_parts=[("cash", 1200)],
                   seats=[dict(name="Sam", you=True, job="", worth=1200, meters=[1, 2, 3, 4]), dict(name="Casey", job="", worth=-1113, meters=[1, 2, 3, 4])]))
ok("the last page is painted for a named reader, and debt reads -$1,113", im.width > 1000 and fp._usd(-1113) == "-$1,113" and fp._usd(0) == "$0")
g3 = open("grindline3d.py", encoding="utf-8").read()
ok("nobody types their dice at a table", '_got8["dice"]' in g3 and "human_count >= 2" in g3)
# --- hand play, week 24: news from one person to another speaks of them by name
_msgs = []
_real_post = T.Table.post
def _spy(self, p, title, lines):
    _msgs.extend((p.name, str(title), str(x)) for x in lines)
    return _real_post(self, p, title, lines)
T.Table.post = _spy
for _sd in range(60, 72):
    B.season(_sd, "careful", "thick", "standard_36", people=3)
T.Table.post = _real_post
import re as _re
_bumps = [m for m in _msgs if "bumped you back" in m[2]]
_rents = [m for m in _msgs if "paid you $" in m[2]]
ok("a bump or a rent from the next chair is told by name", len(_bumps) > 5 and len(_rents) > 5 and not any(_re.search(r"\b[Yy]ou bumped you|\byou you\b", m[2]) for m in _msgs))
ok("nobody is told their own name for what a card did to them", not any(m[2].startswith("Roz Tuttle:") for m in _msgs))
_heads = []
_draw = gp.NEWS.__class__._draw_herald if gp.NEWS is not None else None
if _draw is not None:
    def _spy2(self, week):
        h = _draw(self, week)
        _heads.append(json.dumps(h))
        return h
    gp.NEWS.__class__._draw_herald = _spy2
    for _sd in range(80, 86):
        B.season(_sd, "careful", "thick", "standard_36", people=4)
    gp.NEWS.__class__._draw_herald = _draw
ok("with four people the paper writes about no rival, since none is playing", len(_heads) > 60 and not any(r in h for h in _heads for r in ("Tanner", "Sloane", "Devon")))
import grindline_ui081 as U81
_ch = U81.Chairs({"Tanner Vance": 1, "Casey": 2, "Sam": 3})
_keep = U81._last
U81._last = lambda: None
ok("between two seasons nobody sits, and the board still finds a piece for You", _ch["You"] == 2 and _ch.get("You") == 2 and "You" in _ch)
U81._last = lambda: "Sam"
ok("and once somebody sits it is theirs", _ch["You"] == 3)
U81._last = _keep
print("\nall passed" if not bad else f"\n{len(bad)} FAILED: " + "; ".join(bad))
sys.exit(1 if bad else 0)

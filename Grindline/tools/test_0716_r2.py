"""GRINDLINE 0.7.16 r2 checks (Duet).   python tools/test_0716_r2.py
No window needed. Each check names the fault it guards:
  save      a notice added in r2 is neither stored nor replayed, so a 0.7.16 save replays press for press
  stocks    last week's prices are kept; the change words and the market mood come from the same roll
  numbers   study cards say what the game gives; square buttons say what you get; no "x x x" padding
  type      the bundled fonts are in the build
  install   the installer's sweep only runs from a whole build
"""
import io, json, os, queue, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
FAILS = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (f"   [{detail}]" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def src(fn):
    with io.open(os.path.join(HERE, fn), encoding="utf-8") as fh:
        return fh.read()


# ---- save: unrecorded notices
import grindline_save074 as S
rq, aq = queue.Queue(), queue.Queue()
rec = S.Recorder(rq, aq)
rq.put(("menu_modal", {"id": "desk_career"}, [], ""))
aq._orig = None
rec._orig_get = lambda *a, **k: "1"
check("a normal answer is stored", aq.get() == "1" and rec.answers == ["1"], str(rec.answers))
rq.put(("menu_modal", {"id": "notice_r2"}, [], ""))
rec._orig_get = lambda *a, **k: ""
aq.get()
check("an r2 notice's Continue is not stored", rec.answers == ["1"], str(rec.answers))
rq.put(("menu_modal", {"id": "notice_0716"}, [], ""))
aq.get()
check("a 0.7.16 notice's Continue is still stored (old saves hold it)", rec.answers == ["1", ""], str(rec.answers))
rec2 = S.Recorder(queue.Queue(), queue.Queue())
rec2.start_replay(["a", "b"])
rec2.req_q.put(("menu_modal", {"id": "pick_x"}, [], ""))
first = rec2.ans_q.get()
rec2.req_q.put(("menu_modal", {"id": "notice_r2"}, [], ""))
mid = rec2.ans_q.get()
rec2.req_q.put(("menu_modal", {"id": "pick_y"}, [], ""))
last = rec2.ans_q.get()
check("replay: an r2 notice takes nothing from the saved answers", (first, mid, last) == ("a", "", "b"), str((first, mid, last)))

# ---- stocks and numbers (engine helpers, no season needed)
import grindline_play as gp
gp.PLAY["prices"] = {"XTWN": 120, "CRSC": 54}
gp.PLAY["prices_prev"] = {"XTWN": 100, "CRSC": 60}
check("price change words: up", gp.price_change_words("XTWN") == "up $20 this week", gp.price_change_words("XTWN"))
check("price change words: down", gp.price_change_words("CRSC") == "down $6 this week", gp.price_change_words("CRSC"))
gp.PLAY["prices_prev"] = {}
check("price change words: unknown last week", gp.price_change_words("XTWN") == "no change this week")
for sw, word in ((1, "crash week"), (2, "prices slipped"), (6, "a normal week"), (11, "prices rallied"), (12, "boom week")):
    check(f"market mood for swing {sw}", gp.market_mood(sw) == word, gp.market_mood(sw))
ps = src("grindline_play.py")
check("the season keeps last week's prices before the roll",
      ps.find('PLAY["prices_prev"] = dict(prices)') != -1 and ps.find('PLAY["prices_prev"] = dict(prices)') < ps.find("market_swing = roll_market(rng, data, prices"))


class _P:
    human = True
    credentials = 0
    gear = {}


old_deck = gp.DECK
gp.DECK = object()
check("study card shows the doubled gain the deck layer gives", gp.study_gain_shown(_P(), {"cred": 6}) == 12, str(gp.study_gain_shown(_P(), {"cred": 6})))
gp.DECK = None
check("classic deck: study gain is the course's own", gp.study_gain_shown(_P(), {"cred": 6}) == 6)
gp.DECK = old_deck
check("interview result is told in a window", "The interview: not this time" in ps and "Promoted: you are now" in ps)
check("promo_ready exists for the promotion hint", hasattr(gp, "promo_ready") and gp.promo_ready(None) is False)
check("the viral shift is announced", "Your shift went viral" in ps and 'menu_id="notice_r2"' in ps)

import grindline_squares as SQ
gw = SQ.Squares.gain_words if hasattr(SQ, "Squares") else None
if gw is None:
    cls = [v for v in vars(SQ).values() if isinstance(v, type) and hasattr(v, "gain_words")]
    gw = cls[0].gain_words if cls else None
check("square choices say what you get", gw is not None and gw(None, {"joy": 2}) == "+2 Joy" and gw(None, {"cash": 45}) == "+$45",
      "" if gw is None else str(gw(None, {"joy": 2})))

g3 = src("grindline3d.py")
m = re.search(r"def wrap_lines_0716\(.*?\n(?=def )", g3, re.S)
check("wrap_lines_0716 no longer pads with x", bool(m) and '"x"' not in m.group(0) and "' x'" not in m.group(0))
check("End Week texture is set only on a hover change", "_hover0716" in g3)
check("played cards say PLAYED, not LOCK", '"PLAYED"' in g3 and 'LOCK", 0.68' not in g3)
check("reckless cards show their real hours", "ch = int(ch) + 4" in g3)

# ---- an event moves a stock once, not once per seat (real seasons, headless)
check("event price boost is applied once a week", 'PLAY.get("boost_done") != _bk' in ps and ps.count('prices[tk] = round(prices[tk] * (1.0 + pct))') == 1)
check("a save keeps the price rule it was played under", 'SAVE_REC.options["boost_per_seat"]' in g3 and 'o.get("boost_per_seat", True)' in g3)

# ---- type
for fn in ("Nunito-SemiBold.ttf", "Nunito-Bold.ttf", "Nunito-ExtraBold.ttf", "Nunito-SemiBoldItalic.ttf", "DejaVuSans-Bold.ttf", "OFL.txt"):
    check(f"fonts/{fn} is in the build", os.path.isfile(os.path.join(HERE, "fonts", fn)))

# ---- found by playing a season by hand to its end
sv = src("grindline_save074.py")
check("the three detour events open their own window", 'ev_dict.get("kind") == "detour"' in g3 and "unsaved16=True" in g3)
check("a window added after the first build is never stored in a save", 'req[1].get("unsaved16")' in sv)
import grindline_deck as _gd
check("the news says 'you wave', not 'You waves'", _gd.fix_you("You waves from the lot. Mind the hallway, You.") == "You wave from the lot. Mind the hallway, you.",
      _gd.fix_you("You waves from the lot. Mind the hallway, You."))
_wt = json.load(open(os.path.join(HERE, "grindline_window_text.json"), encoding="utf-8"))["dilemmas"]
_ht = json.load(open(os.path.join(HERE, "grindline_heart.json"), encoding="utf-8"))
_dl = []


def _walk(o):
    if isinstance(o, dict):
        if str(o.get("id", "")).startswith("dl_") and "options" in o:
            _dl.append(o)
        for v in o.values():
            _walk(v)
    elif isinstance(o, list):
        for v in o:
            _walk(v)


_walk(_ht)
_bad = []
for d in _dl:
    btn = {o["label"]: o["button_label"] for o in _wt.get(d["id"], {}).get("options", [])}
    for o in d["options"]:
        if o["effects"].get("job_lost") and o["label"] in btn and "job" not in btn[o["label"]]:
            _bad.append(d["id"])
check("a choice that costs your job says so on its button", bool(_dl) and not _bad, ", ".join(_bad))
import grindline_play as _gp16


class _S:
    human, burnout_lost, name = True, False, "You"


_shown = []
_me, _q = _S(), type("Q", (), {"human": False, "burnout_lost": False, "name": "Tanner Vance", "loft_owned": True})()
_keep, _tell = dict(_gp16.PLAY), _gp16.tell
import grindline076 as _g76
_race = _g76.race
_g76.race = lambda *a, **k: {"paths": {"early_retirement": {"pct": 94, "badge": None, "closed": False}}}
_gp16.tell = lambda p, t, l, menu_id="": _shown.append(t)
_gp16.PLAY.update({"me": _me, "on": True, "auto": False, "near_win_told": set()})
_gp16._near_win_note_0716([_me, _q], {}, {}, {}, 17, 6)
_gp16._near_win_note_0716([_me, _q], {}, {}, {}, 18, 6)
_g76.race, _gp16.tell = _race, _tell
_gp16.PLAY.clear(); _gp16.PLAY.update(_keep)
check("you are told once when a rival is about to win", _shown == ["Tanner could win soon"], str(_shown))
check("the final standings stand in real columns", "_finale_table_0716" in g3 and "FINALE_CELLS_0716" in g3)

# ---- install
ins = src(os.path.join("tools", "install.ps1"))
check("installer sweep is guarded by the manifest", "MANIFEST_" in ins and "not a whole build" in ins)
v = src("VERSION.txt").strip()
check("VERSION.txt is 0.7.16 or later", v.startswith(("0.7.16", "0.7.17", "0.7.18", "0.8.")), v)

print()
print("ALL 0.7.16 r2 CHECKS PASSED!" if not FAILS else f"{len(FAILS)} FAILED: " + "; ".join(FAILS))
sys.exit(1 if FAILS else 0)

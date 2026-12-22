"""GRINDLINE in the browser: the season runner (2026-12-20).

The browser copy plays the same rules engine as the text edition (grindline_play.py) inside Pyodide. A browser page
can't stop and wait for an answer the way input() does, so this runner uses the text edition's own save design:
a season is fully decided by its seed and its answers. Each time the player answers, the season is played again
from the start with the answers so far (about a quarter of a second for a whole season), and stops at the next
question. The snapshot it hands back to the page holds the question, its buttons, the new lines of the story and
the table (every seat's stat sheet and square), which the page draws on the 3D board.

Nothing here changes the rules: grindline_play.py and its modules run unchanged.
"""
import builtins
import io
import json
import re
import sys
import contextlib

GAME_DIR = "/game"


class _Ask(BaseException):
    """Raised at the first question past the answers we have.

    GEM-372: a BaseException, not an Exception. The travellers wrap each meeting in `except Exception` ("a traveller
    must never stop a turn"), which used to swallow this stop: the page skipped the Postman's letter and showed the
    hand, and the next answers went to the letter instead of the hand."""


def _fresh_modules():
    for name in list(sys.modules):
        if name.startswith("grindline"):
            del sys.modules[name]


def _clean(o, depth=0):
    """A JSON-safe copy (sets to lists, no engine objects, no tuples of card dicts)."""
    if depth > 8:
        return None
    if isinstance(o, dict):
        out = {}
        for k, v in o.items():
            if k in ("candidate",):
                continue
            out[str(k)] = _clean(v, depth + 1)
        return out
    if isinstance(o, (list, tuple)):
        return [_clean(v, depth + 1) for v in o]
    if isinstance(o, (set, frozenset)):
        return sorted(_clean(v, depth + 1) for v in o if isinstance(v, (str, int, float)))
    if isinstance(o, (str, int, float, bool)) or o is None:
        if isinstance(o, float) and o != o:
            return None
        return o
    return str(o)


_NUM = re.compile(r"^\s{1,6}([0-9]{1,2}|[a-z]|b[0-9])\.\s+(.+)$")


def _choices(lines):
    """Numbered or lettered lines just above the question: '   2. Refurbished Laptop ...'."""
    found = []
    for ln in reversed(lines):
        m = _NUM.match(ln)
        if m:
            found.append({"key": m.group(1), "label": m.group(2).strip()})
        elif found and ln.strip() == "":
            break
        elif found and not ln.startswith(" "):
            break
    found.reverse()
    seen, out = set(), []
    for c in found:
        if c["key"] not in seen:
            seen.add(c["key"])
            out.append(c)
    return out


def _table(gp):
    players = list(gp.PLAY.get("players") or [])
    seats = []
    for p in players:
        try:
            sh = gp.stat_sheet(p)
        except Exception:
            sh = None
        if sh:
            sh = _clean(sh)
            sh.pop("deeds", None)
            sh.pop("holdings", None)
            seats.append(sh)
    data = gp.PLAY.get("data") or {}
    meta = data.get("meta") or {}
    me = gp.PLAY.get("me")
    hand = []
    if me is not None:
        for c in list(getattr(me, "hand", []) or []):
            if isinstance(c, dict):
                hand.append({"name": c.get("name", c.get("type", "?")), "type": c.get("type", ""),
                             "id": c.get("id", ""), "hours": c.get("hours", 0), "text": c.get("text", "")})
    barnaby = None
    deck = getattr(gp, "DECK", None)
    if deck is not None and getattr(deck, "vance", None) is not None:
        barnaby = {"name": getattr(deck, "sname", "Barnaby Quill"), "pos": int(deck.vance)}
    travellers = []
    tv = getattr(gp, "TRAVELLERS", None)
    if tv is not None:
        try:
            for t in getattr(tv, "list", []) or []:
                if t.get("id") in (getattr(tv, "pos", {}) or {}):
                    travellers.append({"id": t["id"], "name": t.get("name", t["id"]), "art": t.get("art", ""),
                                       "pos": int(tv.pos[t["id"]])})
        except Exception:
            travellers = []
    spaces = [{"name": s.get("name", ""), "type": s.get("type", s.get("kind", ""))}
              for s in (data.get("board_spaces") or [])]
    order = []
    try:
        import grindline_board as gb
        order = list(gb.BOARD.order)
    except Exception:
        pass
    return {"week": gp.PLAY.get("week", 0), "max_weeks": meta.get("max_weeks"), "seats": seats,
            "me": getattr(me, "name", None), "hand": hand, "barnaby": barnaby, "travellers": travellers, "spaces": spaces, "order": order,
            "last_roll": _clean(gp.PLAY.get("last_roll")), "win": _clean(gp.PLAY.get("win"))}


def _goals(gp):
    """The Goals page (0.7.17's, on the PC in grindline_ui0717_pages.py): what each of the five wins asks for, what is met,
    and how close every seat is. Reads only: the same table the game judges by, no dice, nothing kept."""
    import grindline076
    play, me = gp.PLAY, gp.PLAY.get("me")
    data, prices, deeds = play.get("data"), play.get("prices"), play.get("deeds_by_id")
    if me is None or not data or not prices:
        return None
    wk, swing, div = int(play.get("week") or 1), int(play.get("market_swing", 6) or 6), gp.TUNE.get("bankdiv", 100)
    wc, m, bad = data["win_conditions"], me.meters(data, prices, deeds), me.count_burnout_hangry()
    worth, r17 = me.net_worth(prices, deeds), getattr(gp, "R17", None)

    def usd(n):
        return ("-" if n < 0 else "") + f"${abs(int(n)):,}"

    def money(marks):
        return [f"Worth {usd(worth)} of {usd(marks * div)}", m["bankroll"] >= marks]

    def upto(name, have, want):
        return [f"{name} {int(have)} of {int(want)}", have >= want]
    clean = ["no Burnout or Hangry cards", bad <= 0]
    er, co, pm, ms, fm = (wc.get(k) or {} for k in ("early_retirement", "corner_office", "polymath", "market_singularity", "four_meter"))
    t = wc["standard_target"]
    mk = r17.get("market") if r17 is not None else None
    liquid = me.cash + me.portfolio_value(prices) + (mk.net_worth(me) if mk is not None else 0)
    homes = {1: "a Midtown Studio or better", 2: "a Northgate Condo or better", 3: "the Harborline Loft"}
    need = {"four_meter": [money(t), upto("Clout", m["clout"], t), upto("Credentials", m["credentials"], t), upto("Joy", m["joy"], t)]
            + ([clean, ["no debt", me.debt <= 0]] if fm.get("clean_required") else []),
            "early_retirement": [money(er["bankroll"]), upto("Joy", m["joy"], er["joy"]), ["own the Harborline Loft", bool(me.loft_owned)],
                                 ["no debt", me.debt <= er["max_debt"]]],
            "corner_office": [upto("Tier", me.tier, co["min_tier"]), upto("Clout", m["clout"], co["clout"]), money(co["bankroll"]),
                              upto("Joy", m["joy"], co.get("min_joy", 0)),
                              [homes.get(co.get("min_housing_idx", 0), "a home"), me.housing_idx >= co.get("min_housing_idx", 0)]],
            "polymath": [upto("Credentials", m["credentials"], pm["credentials"]), upto("Study tracks", len(me.completed_tracks), pm["min_tracks"]),
                         upto("Tier", me.tier, pm.get("min_tier", 0)), money(pm.get("min_bankroll", 0)), upto("Joy", m["joy"], pm["joy"]), clean],
            "market_singularity": [[f"Worth {usd(worth)} of {usd(ms['net_worth'])}", m["net_worth"] >= ms["net_worth"]],
                                   upto("Different shares or funds", sum(1 for q in me.portfolio.values() if q > 0), ms["min_tickers_held"]),
                                   ["then a good week on the Exchange" if r17 is not None else "a boom week", swing >= 10]]}
    if er.get("min_liquid_after_loft"):
        need["early_retirement"].append([f"{usd(er['min_liquid_after_loft'])} in cash, shares and 401k", liquid >= er["min_liquid_after_loft"]])
    if co["max_week"] < 999:
        need["corner_office"].append([f"by week {co['max_week']}", wk <= co["max_week"]])
    if me.fired_count or me.evicted_count:
        need["corner_office"].append(["never fired, never evicted", False])
    names = {"early_retirement": "Early Retirement", "corner_office": "Corner Office", "polymath": "Polymath",
             "four_meter": "Four-Meter Finish", "market_singularity": "Market Singularity"}
    mine = grindline076.race(me, data, prices, deeds, wk, swing)["paths"]
    order = sorted(names, key=lambda k: (mine[k]["closed"], -mine[k]["pct"]))
    seats, brink = [], play.get("brink") or {}
    for p in play.get("players") or []:
        r, q = grindline076.race(p, data, prices, deeds, wk, swing), p.meters(data, prices, deeds)
        titles = (getattr(p, "path", None) or {}).get("titles") or []
        seats.append({"name": p.name, "you": bool(getattr(p, "human", False)), "job": titles[p.tier - 1] if 0 < p.tier <= len(titles) else "",
                      "tier": int(p.tier), "worth": int(p.net_worth(prices, deeds)), "cash": int(p.cash),
                      "clout": int(q["clout"]), "credentials": int(q["credentials"]), "joy": int(q["joy"]),
                      "goal": names[r["best"]], "pct": r["paths"][r["best"]]["pct"], "brink": bool(brink.get(p.name))})
    seats.sort(key=lambda s: -s["pct"])
    return {"wins": [{"id": k, "name": names[k], "pct": mine[k]["pct"], "closed": bool(mine[k]["closed"]),
                      "needs": [[w, bool(ok)] for w, ok in need[k]]} for k in order], "seats": seats}


def _letters():
    """A window with no letter cannot be opened by a typed answer, and this page answers by typing. The 401k (0.7.17) came
    without one. It gets "k" here, on the page's side only: the rules' files stay the desktop's, and if they give it a
    letter of their own, theirs is used. Rules without this part are left alone."""
    try:
        import grindline_rules0717 as r17
    except ImportError:
        return
    plain = r17.Rules0717.desk_options

    def lettered(self, p, ctx=None):
        out = plain(self, p, ctx)
        used = {o.get("letter") for o in out}
        for o in out:
            if o.get("key") == "k401" and not o.get("letter") and "k" not in used:
                o["letter"] = "k"
        return out
    r17.Rules0717.desk_options = lettered


def play(argv_json, answers_json):
    """Play the season from the start with these answers. Returns a JSON snapshot of the next question."""
    argv = json.loads(argv_json)
    answers = list(json.loads(answers_json))
    _fresh_modules()
    if GAME_DIR not in sys.path:
        sys.path.insert(0, GAME_DIR)
    out = io.StringIO()
    marks = []                       # length of the transcript when each answer was taken
    state = {"i": 0, "prompt": None, "menu": None}
    real_input = builtins.input

    def answer(prompt=""):
        i = state["i"]
        if i < len(answers):
            out.write(str(prompt) + str(answers[i]) + "\n")
            marks.append(out.tell())
            state["i"] = i + 1
            return answers[i]
        state["prompt"] = str(prompt)
        gpm = sys.modules.get("grindline_play")      # the menu now: the engine clears it on the way out
        try:
            menu = gpm.current_menu() if gpm is not None else None
            state["menu"] = _clean(menu) if menu else None
        except Exception:
            state["menu"] = None
        raise _Ask()

    builtins.input = answer
    old_argv = sys.argv
    sys.argv = ["grindline"] + argv
    result = {"done": False, "error": None}
    gp = None
    try:
        with contextlib.redirect_stdout(out):
            import grindline_play as gp
            gp.ask = answer
            _letters()
            try:
                gp.main()
                result["done"] = True
            except _Ask:
                pass
            except SystemExit:
                result["done"] = True
    except Exception as e:                       # a rules bug: show it, keep the answers so a save is not lost
        import traceback
        result["error"] = traceback.format_exc()[-2000:]
    finally:
        builtins.input = real_input
        sys.argv = old_argv
    text = out.getvalue()
    used = state["i"]
    start = marks[used - 1] if used >= 1 else 0
    new_lines = text[start:].splitlines()
    result.update({
        "answers_used": used,
        "stale": used < len(answers),            # the season ended (or broke) before using every answer
        "prompt": state["prompt"],
        "lines": new_lines,
        "transcript_tail": text.splitlines()[-400:],
        "choices": _choices(new_lines),
    })
    if gp is not None:
        result["menu"] = state["menu"]
        try:
            result["table"] = _table(gp)
        except Exception as e:
            result["table"] = None
            result["table_error"] = str(e)
        try:
            result["goals"] = _goals(gp)
        except Exception as e:                   # an older season's rules may lack a part: the page then hides its button
            result["goals"] = None
            result["goals_error"] = str(e)
    return json.dumps(result)

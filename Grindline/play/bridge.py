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
    """Raised at the first question past the answers we have. Not an Exception: the game has places that catch those and
    carry on, and then the player never saw the question."""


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
    spaces = [{"name": s.get("name", ""), "type": s.get("type", s.get("kind", ""))}
              for s in (data.get("board_spaces") or [])]
    order = []
    try:
        import grindline_board as gb
        order = list(gb.BOARD.order)
    except Exception:
        pass
    return {"week": gp.PLAY.get("week", 0), "max_weeks": meta.get("max_weeks"), "seats": seats,
            "me": getattr(me, "name", None), "hand": hand, "barnaby": barnaby, "spaces": spaces, "order": order,
            "last_roll": _clean(gp.PLAY.get("last_roll")), "win": _clean(gp.PLAY.get("win"))}


def _faces(gp, menu):
    """What each card in the hand says, in the PC game's own words (grindline_webwords is copied from the PC files at build time)."""
    import grindline_webwords as W
    me, data = gp.PLAY.get("me"), gp.PLAY.get("data") or {}
    W.LATEST_STATE["week"] = gp.PLAY.get("week") or 1
    first = {}
    for o in menu.get("options") or []:
        if o.get("candidate") is not None and o["hand_idx"] >= 0:
            first.setdefault(o["hand_idx"], o)
    out = []

    def face(card, cand, o, h):
        act = cand[2] if cand else str(card.get("type") or "")
        ch = int((o or h).get("cost_hours") or 0)
        pay = gp.PLAY.get("web_shift_pay", 0)
        words = ""
        try:
            eff = W._describe_card_for_ui(me, card, act, cand[3] if cand else card, ch, cand[5] if cand else int(h.get("cost_cash") or 0), pay, bool(cand), "")[0]
            words = W.effect_words(eff, act, card, ch)
        except Exception as e:
            words = str((o or h).get("effect") or "")
        if act in ("shift",) and o:                       # the pay the rules will really give, already worked out for this button
            words = str(o.get("effect") or words).split(",")[0]
        state = "over" if o and o.get("overtime") else "play"
        if not o:
            state, words = W._why_words(h.get("disabled_reason"), ch)
        cid = (o or h).get("card_id") or card.get("id") or ""
        kind = act if act in ("promise", "milestone", "item", "clutter") else str(card.get("type") or act)
        return {"id": cid, "art": [cid, str(card.get("_base") or ""), W.ALIAS.get(cid, "")], "name": (o or h).get("label") or h.get("name"), "kind": kind, "tint": W.TYPE.get(kind, W.TYPE["perk"]),
                "hours": ch, "words": words, "state": state, "key": o["key"] if o else None, "cost": (o or h).get("cost"),
                "line": (o or h).get("effect_line"), "flavor": (o or h).get("flavor"), "why": h.get("disabled_reason") if not o else None}

    for h in menu.get("hand_cards") or []:
        o = first.get(h["idx"])
        out.append(face(me.hand[h["idx"]], o["candidate"] if o else None, o, h))
    for o in menu.get("special_cards") or []:
        pl = o["candidate"][3]
        out.append(face(pl if isinstance(pl, dict) else {}, o["candidate"], o, o))
    order = {"play": 0, "over": 0, "no": 1, "done": 2}
    out.sort(key=lambda c: order.get(c["state"], 1))       # cards you can play stand first
    return out


def _more(gp):
    """The rest of the table: closest finish, prices, headlines, what everybody did last, and your weekly ability."""
    P = gp.PLAY
    out = {"finish": "", "prices": [], "headlines": [], "moves": [], "ability": ""}
    data, prices, deeds, me = P.get("data") or {}, P.get("prices") or {}, P.get("deeds_by_id") or {}, P.get("me")
    try:
        import grindline076 as G
        text = (G._load(G.TEXT_FILE).get("race_strip") or {})
        rows = G.race_rows(P.get("players") or [], data, prices, deeds, P.get("week") or 1, P.get("market_swing") or 6, text=text)
        you = next((r for r in rows if r["is_you"]), None)
        if you:
            badge = {"LOFT + $0 DEBT": "needs the Loft, no debt", "BOOM LIVE": "boom week now", "WAIT: BOOM": "waits for a good week on the Exchange", "CLOSED": "too late now"}
            b = badge.get(you.get("badge"), you.get("badge") or "")
            out["finish"] = "Closest finish: %s %d%%" % (you["label"], you["pct"]) + (" (%s)" % b if b else "")
    except Exception as e:
        out["finish_error"] = repr(e)
    prev = P.get("prices_prev") or {}
    out["prices"] = [[k, round(float(v)), round(float(v) - float(prev.get(k, v)))] for k, v in prices.items()]
    if me is not None:
        try:
            out["headlines"] = list((gp.stat_sheet(me).get("news_effect") or {}).get("headlines") or [])
        except Exception:
            pass
        d = next((d for d in ((P.get("menu") or {}).get("desk") or []) if d.get("key") == "sheet"), None)
        out["ability"] = d.get("note", "") if d else ""
    for name, plays in (P.get("play_history") or {}).items():
        for x in plays[-2:]:
            if x.get("week") == P.get("week"):
                out["moves"].append({"who": name, "text": x.get("caption", "")})
    return out


def play(argv_json, answers_json, live=None):
    """Play the season from the start with these answers. Returns a JSON snapshot of the next question.
    live: in a browser that can pause Python (JSPI) this takes a snapshot, waits, and gives the next answer, or None to stop.
    The season then simply goes on, and nothing is played again."""
    argv = json.loads(argv_json)
    answers = list(json.loads(answers_json))
    _fresh_modules()
    if GAME_DIR not in sys.path:
        sys.path.insert(0, GAME_DIR)
    out = io.StringIO()
    marks = []                       # length of the transcript when each answer was taken
    state = {"i": 0, "prompt": None, "menu": None, "more": None, "faces": None, "note": None, "stop": False}
    real_input = builtins.input

    def answer(prompt=""):
        if state["stop"]:                        # already at the open question: nothing may be asked after it
            raise _Ask()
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
            state["more"] = _clean(_more(gpm)) if gpm is not None and gpm.PLAY.get("players") else None
            state["faces"] = _clean(_faces(gpm, menu)) if menu and menu.get("id") == "human_pick" else None
        except Exception as e:
            state["note"] = repr(e)
        if live is not None:
            got = live(json.dumps(snapshot()))
            if got is not None:
                answers.append(str(got))
                state.update(prompt=None, menu=None, more=None, faces=None, note=None)
                return answer(prompt)
        state["stop"] = True
        raise _Ask()

    def snapshot():
        text = out.getvalue()
        used = state["i"]
        new_lines = text[marks[used - 1] if used >= 1 else 0:].splitlines()
        res = dict(result, answers_used=used, stale=used < len(answers), prompt=state["prompt"], lines=new_lines, choices=_choices(new_lines))
        g = sys.modules.get("grindline_play")
        if g is not None:
            res.update({k: state[k] for k in ("menu", "more", "faces", "note")})
            try:
                res["table"] = _table(g)
            except Exception as e:
                res["table"], res["table_error"] = None, str(e)
        return res

    builtins.input = answer
    old_argv = sys.argv
    sys.argv = ["grindline"] + argv
    result = {"done": False, "error": None}
    gp = None
    try:
        with contextlib.redirect_stdout(out):
            import grindline_play as gp
            gp.ask = answer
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
    return json.dumps(snapshot())

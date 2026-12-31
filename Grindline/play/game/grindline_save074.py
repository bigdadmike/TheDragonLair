#!/usr/bin/env python3
"""GRINDLINE 0.7.4 save and load for the 3D table.

A season is decided by its seed, its options and every answer you give, so a save holds exactly those (the same idea
as the text front, grindline.py). The engine talks to the table through two queues: REQ_Q (the engine asks) and ANS_Q
(the table answers). This module records every answer the engine takes from ANS_Q, in order. Loading starts the
same season and feeds the recorded answers straight back without showing anything, then hands the table to you at
the exact screen you saved on, mid-week included.

  Manual save   F5 or Ctrl+S, or the Save button on the top bar. Saves to saves/slot1.json.
  Autosave      at the end of every week, to saves/autosave.json.
  Continue      on the title screen loads the newest of the two.
  Checks        each save stores a fingerprint (week, and every player's cash, tier and square). After loading,
                the replayed season must match it; if it doesn't, you get a clear message and a fresh game.

Save format (JSON, "format": "grindline-save", "format_version": 2):
  game_version, saved_at, label, options {seed, path, difficulty, dice, players, mode, legacy flags},
  answers [...], week, fingerprint {...}, extra {}   <- room for later builds (0.7.5 property state goes here
  only if it ever stops being decided by the answers; today it is, so it needs nothing).
Answers are JSON: strings, numbers, null, {"pick": i} for the i-th card candidate offered, {"tuple": [...]} for
desk picks and other tuples.
"""
from __future__ import annotations

import json
import os
import queue
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FORMAT = "grindline-save"
FORMAT_VERSION = 2
PASS_THROUGH = {"quit_game", "done", "sunday"}       # engine messages that are not answered
UNRECORDED_MENU_IDS = {"notice_r2", "title_load", "title_room"}                  # 0.7.16 r2: notices whose Continue press is never stored
_LOCK = threading.Lock()


def save_dir():
    alt = os.environ.get("GRINDLINE_SAVE_DIR")          # r2: tests save here, never over the player's own season
    if alt:
        os.makedirs(alt, exist_ok=True)
        return alt
    d = os.path.join(HERE, "saves")
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".write_test")
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        return d
    except OSError:
        alt = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "Grindline", "saves")
        os.makedirs(alt, exist_ok=True)
        return alt


def slot_path(name="slot1"):
    return os.path.join(save_dir(), f"{name}.json")


def _jsonable(v):
    try:
        json.dumps(v)
        return True
    except (TypeError, ValueError):
        return False


class Recorder:
    def __init__(self, req_q, ans_q):
        self.req_q = req_q
        self.ans_q = ans_q
        self.answers = []
        self.replay = []
        self.replaying = False
        self.last_req = None
        self.options = {}
        self.on_replay_done = None
        self.on_live_put = None          # callback(kind) for every message the table will see (autosave, checks)
        self.fp_fn = None                # callback() -> fingerprint of the season right now
        self.fp_last = None              # fingerprint taken when the engine last asked something
        self.replay_total = 0
        self._orig_put = req_q.put
        self._orig_get = ans_q.get
        req_q.put = self._put
        ans_q.get = self._get

    # ---- queue wrappers (worker thread) ----
    def _put(self, item, *a, **k):
        kind = item[0] if isinstance(item, tuple) and item else None
        if kind not in PASS_THROUGH:
            self.last_req = item
        if self.replaying and self.replay and kind not in ("quit_game", "done"):
            return None                       # replaying: the table shows nothing (not even the Sunday screens)
        if callable(self.fp_fn):
            try:
                self.fp_last = self.fp_fn()
            except Exception:
                pass
        if callable(self.on_live_put):
            try:
                self.on_live_put(kind)
            except Exception as exc:
                print(f"[save074] live put hook: {exc}")
        return self._orig_put(item, *a, **k)

    def _unrecorded(self):
        """0.7.16 r2: a notice window whose one Continue press is not part of the saved season (see gp.tell)."""
        req = self.last_req
        try:
            if (isinstance(req, tuple) and len(req) > 1 and req[0] == "city_event" and isinstance(req[1], dict)
                    and req[1].get("unsaved16")):
                return True                   # an event window added after the first 0.7.16 build (found in hand play:
                                              # storing it made a season saved before it land on the wrong answers)
            return (isinstance(req, tuple) and len(req) > 1 and req[0] == "menu_modal" and isinstance(req[1], dict)
                    and str(req[1].get("id") or "") in UNRECORDED_MENU_IDS)
        except Exception:
            return False

    def _get(self, *a, **k):
        if self._unrecorded():
            if self.replaying and self.replay:
                return ""                     # nothing was stored for it, so nothing is taken from the replay
            return self._orig_get(*a, **k)    # live: shown and answered, not stored
        if self.replaying and self.replay:
            enc = self.replay.pop(0)
            ans = self.decode(enc)
            if os.environ.get("GRINDLINE_SAVE_DEBUG"):
                print(f"[save074] replay {self.replay_total - len(self.replay)}/{self.replay_total}: "
                      f"{(self.last_req or ('?',))[0]} "
                      f"{(self.last_req[1].get('id') if len(self.last_req or ()) > 1 and isinstance(self.last_req[1], dict) else '')} <- {enc!r}", flush=True)
            with _LOCK:
                self.answers.append(enc)
            if not self.replay:
                self.replaying = False
                try:                          # anything the table put in the queue during the replay is stray
                    while True:
                        self.ans_q.get_nowait()
                except queue.Empty:
                    pass
                cb = self.on_replay_done
                if callable(cb):
                    try:
                        cb()
                    except Exception as exc:
                        print(f"[save074] replay done hook: {exc}")
            return ans
        ans = self._orig_get(*a, **k)
        enc = self.encode(ans)
        if os.environ.get("GRINDLINE_SAVE_DEBUG"):
            print(f"[save074] live {len(self.answers) + 1}: {(self.last_req or ('?',))[0]} "
                  f"{(self.last_req[1].get('id') if len(self.last_req or ()) > 1 and isinstance(self.last_req[1], dict) else '')} -> {enc!r}", flush=True)
        with _LOCK:
            self.answers.append(enc)
        return ans

    # ---- answer encoding ----
    def encode(self, ans):
        req = self.last_req
        if isinstance(req, tuple) and req and req[0] == "pick":
            cands = req[2] if len(req) > 2 else []
            if ans is None:
                return None
            for i, c in enumerate(cands):
                if c is ans:
                    return {"pick": i}
            if isinstance(ans, tuple):
                return {"tuple": [x if _jsonable(x) else str(x) for x in ans]}
        if isinstance(ans, tuple):
            return {"tuple": [x if _jsonable(x) else str(x) for x in ans]}
        if ans is None or isinstance(ans, (str, int, float, bool)):
            return ans
        if _jsonable(ans):
            return {"raw": ans}
        return str(ans)

    def decode(self, enc):
        if isinstance(enc, dict):
            if "pick" in enc:
                req = self.last_req
                cands = req[2] if (isinstance(req, tuple) and len(req) > 2 and req[0] == "pick") else []
                i = int(enc["pick"])
                return cands[i] if 0 <= i < len(cands) else None
            if "tuple" in enc:
                return tuple(enc["tuple"])
            if "raw" in enc:
                return enc["raw"]
        return enc

    # ---- replay ----
    def start_replay(self, answers):
        with _LOCK:
            self.answers = []
        self.replay = list(answers)
        self.replay_total = len(self.replay)
        self.replaying = bool(self.replay)

    def reset(self):
        with _LOCK:
            self.answers = []
        self.replay = []
        self.replaying = False
        self.last_req = None


def fingerprint(gp, week):
    out = {"week": int(week or 0), "players": []}
    for p in list((gp.PLAY or {}).get("players_ref") or []):
        out["players"].append([p.name, round(float(p.cash), 2), int(p.tier), int(p.pos)])
    return out


def same_fp(a, b):
    if not a or not b:
        return True
    return a.get("week") == b.get("week") and [list(x) for x in a.get("players", [])] == [list(x) for x in b.get("players", [])]


def write(path, rec, label, week, fp, game_version, extra=None):
    with _LOCK:
        answers = list(rec.answers)
    doc = {"format": FORMAT, "format_version": FORMAT_VERSION, "game_version": game_version,
           "saved_at": time.strftime("%Y-%m-%d %H:%M"), "label": label, "options": dict(rec.options),
           "week": int(week or 0), "answers": answers, "fingerprint": fp, "extra": dict(extra or {})}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=0, separators=(",", ":"))
    os.replace(tmp, path)
    return doc


def read(path):
    """Returns (doc, None) or (None, reason for the player)."""
    if not os.path.exists(path):
        return None, "No saved game yet."
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception:
        return None, "That save file is damaged and can't be read."
    if doc.get("format") != FORMAT:
        return None, "That save is from the text version of GRINDLINE; it can't be opened on the 3D table."
    if int(doc.get("format_version", 0)) > FORMAT_VERSION:
        return None, "That save is from a newer GRINDLINE. Update the game to continue it."
    return doc, None


def newest():
    """The newest readable save (slot or autosave): (path, doc) or (None, None). A season that is over only when none is still running."""
    best = (None, None, (False, -1.0))
    for nm in ("slot1", "autosave") + PLACES:
        p = slot_path(nm)
        doc, _ = read(p)
        if doc:
            t = (not done(doc), os.path.getmtime(p))
            if t > best[2]:
                best = (p, doc, t)
    return best[0], best[1]


# ---- 0.9.1: a place for each game. Until then every new season was saved over the last one, so two people at one computer took turns losing theirs.
PLACES = ("game1", "game2", "game3")


def gid(doc):
    """Which game a save belongs to."""
    o = (doc or {}).get("options") or {}
    return str(o.get("gid") or f"seed{o.get('seed')}")


def places():
    """[(name, doc or None)] for the three places."""
    return [(n, read(slot_path(n))[0]) for n in PLACES]


def done(doc):
    return bool(((doc or {}).get("extra") or {}).get("done"))


def free_place():
    """An empty place, or one whose season is over. None while all three hold a season that still runs."""
    ps = places()
    return next((n for n, d in ps if d is None and not os.path.isfile(slot_path(n))), None) or next((n for n, d in ps if d is not None and done(d)), None)


def list_saves():
    """Every game that can be picked on Load a Game: the three places, and an older save that has no place yet. The newest first."""
    out, seen = [], set()
    for n in PLACES + ("autosave", "slot1"):
        d = read(slot_path(n))[0]
        if d is not None and gid(d) not in seen:
            seen.add(gid(d))
            out.append({"name": n, "path": slot_path(n), "doc": d, "time": os.path.getmtime(slot_path(n))})
    return sorted(out, key=lambda x: -x["time"])


def put(place, doc):
    """The same save in the game's own place. Another season that is still there is kept under a name of its own first."""
    p = slot_path(place)
    old = read(p)[0]
    kept = None
    if os.path.isfile(p) and (old is None or gid(old) != gid(doc)) and not done(old):
        kept = os.path.join(os.path.dirname(p), "kept_" + time.strftime("%Y%m%d-%H%M%S") + f"_{place}.json")
        os.replace(p, kept)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=0, separators=(",", ":"))
    os.replace(p + ".tmp", p)
    return kept


def mark_done(place, g):
    """The season in this place is over: a new game may have the place."""
    for nm in (place, "autosave", "slot1"):                # and Continue doesn't offer it as a game that still runs
        d = read(slot_path(nm))[0]
        if d is not None and gid(d) == g and not done(d):
            t = os.path.getmtime(slot_path(nm))
            d.setdefault("extra", {})["done"] = True
            put(nm, d)
            os.utime(slot_path(nm), (t, t))


def keep_old(version):
    """0.8.1 (PC-Ops, Michael's 0.7.15 season): a season this build can't open is copied to kept_<version>_... before a new one is saved. Returns the names."""
    out = []
    for nm in ("slot1", "autosave"):
        src = slot_path(nm)
        if not os.path.isfile(src):
            continue
        dst = os.path.join(os.path.dirname(src), f"kept_{version or 'old'}_{nm}.json")
        n = 2
        with open(src, "rb") as f:
            body = f.read()
        while os.path.isfile(dst):
            with open(dst, "rb") as f:
                if f.read() == body:
                    break
            dst = os.path.join(os.path.dirname(src), f"kept_{version or 'old'}_{nm}_{n}.json")
            n += 1
        else:
            with open(dst, "wb") as f:
                f.write(body)
            out.append(os.path.basename(dst))
    return out


def compatible(doc, game_version):
    """Saves replay answers through the rules, so they need the same rules build (same x.y.z; a hotfix suffix is fine)."""
    def core(v):
        return ".".join(str(v or "").strip().split("-")[0].split(".")[:3])
    return bool(core(doc.get("game_version"))) and core(doc.get("game_version")) == core(game_version)

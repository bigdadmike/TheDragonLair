"""GRINDLINE music player and Holiday Event switch (0.7.14, GEM-235 and GEM-236).

- Reads audio/music/music_manifest.json (made by tools/music/render.py) and plays .ogg tracks through
  Panda3D's music manager, separate from the sound effects.
- Title screen: the title theme, looping. During a season: a shuffled playlist of the board tracks; the
  Night Market track only joins when that expansion is on, Brink of Payday only from Act 3, and the holiday
  carols only while the Holiday Event is on. Tracks crossfade (about 1 s) and the music ducks under the
  Herald and cut-ins.
- Settings (grindline_settings.json, merged with the sound-effect keys): music_volume, music_muted,
  music_shuffle, holiday_event (true, false, or null/absent for automatic: on from Dec 1 to Jan 6 by the PC's
  clock). The same key is read by grindline_travellers.holiday_event_enabled() for the holiday Santa traveller.
- No files, no Panda3D, or a broken file: the player stays silent and never raises.

This module has no Ursina imports, so tests can drive it with a fake clock and no sound card.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILENAME = "grindline_settings.json"
MUSIC_DIRS = (os.path.join(HERE, "audio", "music"), os.path.join(HERE, "Grindline", "audio", "music"))
DEFAULTS = {"music_volume": 0.45, "music_muted": False, "music_shuffle": True, "holiday_event": "auto"}
_HOL_TO_JSON = {"auto": None, "on": True, "off": False}


def _hol_from_json(v):
    if v is True or v == "on":
        return "on"
    if v is False or v == "off":
        return "off"
    return "auto"
CROSSFADE_S = 1.0
DUCK_LEVEL = 0.40
HOLIDAY_WINDOW = ((12, 1), (1, 6))          # Dec 1 .. Jan 6, inclusive


def holiday_in_season(today=None):
    d = today or _dt.date.today()
    (m1, d1), (m2, d2) = HOLIDAY_WINDOW
    return (d.month, d.day) >= (m1, d1) or (d.month, d.day) <= (m2, d2)


def load_settings(base_dir=HERE):
    out = dict(DEFAULTS)
    for p in (os.path.join(base_dir, SETTINGS_FILENAME), os.path.join(os.path.expanduser("~"), "." + SETTINGS_FILENAME)):
        if os.path.isfile(p):
            try:
                d = json.load(open(p, encoding="utf-8"))
                if isinstance(d, dict):
                    for k in DEFAULTS:
                        if k in d:
                            out[k] = d[k]
                    break
            except Exception:
                pass
    try:
        out["music_volume"] = round(max(0.0, min(1.0, float(out["music_volume"]))), 3)
    except (TypeError, ValueError):
        out["music_volume"] = DEFAULTS["music_volume"]
    out["music_muted"] = bool(out["music_muted"])
    out["music_shuffle"] = bool(out["music_shuffle"])
    out["holiday_event"] = _hol_from_json(out.get("holiday_event"))
    return out


def save_settings(values, base_dir=HERE):
    """Merge `values` into grindline_settings.json, keeping every other key (sound effects, etc.)."""
    for p in (os.path.join(base_dir, SETTINGS_FILENAME), os.path.join(os.path.expanduser("~"), "." + SETTINGS_FILENAME)):
        try:
            cur = {}
            if os.path.isfile(p):
                try:
                    cur = json.load(open(p, encoding="utf-8"))
                    if not isinstance(cur, dict):
                        cur = {}
                except Exception:
                    cur = {}
            cur.update(values)
            tmp = f"{p}.{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(cur, f, indent=2, sort_keys=True)
                f.write("\n")
            os.replace(tmp, p)
            return p
        except OSError:
            continue
    return None


def load_manifest():
    for d in MUSIC_DIRS:
        p = os.path.join(d, "music_manifest.json")
        if os.path.isfile(p):
            try:
                doc = json.load(open(p, encoding="utf-8"))
                tracks = []
                for t in doc.get("tracks", []):
                    fp = os.path.join(d, str(t.get("file", "")))
                    if os.path.isfile(fp):
                        t = dict(t)
                        t["path"] = fp
                        tracks.append(t)
                return tracks
            except Exception:
                return []
    return []


class _Voice:
    """One playing track: a Panda3D AudioSound (or None when headless) plus its fade state."""

    def __init__(self, track, sound, now):
        self.track = track
        self.sound = sound
        self.started = now
        self.level = 0.0          # 0..1 fade level
        self.target = 1.0
        self.length = float(track.get("seconds") or 90.0)
        if sound is not None:
            try:
                ln = float(sound.length())
                if ln > 1.0:
                    self.length = ln
            except Exception:
                pass


class MusicPlayer:
    def __init__(self, base_dir=HERE, loader=None, tracks=None, today=None, seed=None):
        self.base_dir = base_dir
        self.settings = load_settings(base_dir)
        self.tracks = tracks if tracks is not None else load_manifest()
        self._load_sound = loader          # callable(path) -> sound or None; None = headless
        self.rng = random.Random(seed)
        self.today = today
        self.context = "title"             # "title" or "board"
        self.act = 1
        self.expansions = set()
        self.voices = []
        self.bag = []
        self.last_id = None
        self.duck = 0.0                    # 0 = full, 1 = fully ducked
        self.duck_target = 0.0
        self.history = []                  # (time, track id) for tests and the journal
        self.clock = 0.0
        self._board_started = False

    # ---------------------------------------------------------------- settings
    def holiday_on(self):
        mode = self.settings.get("holiday_event", "auto")
        if mode == "on":
            return True
        if mode == "off":
            return False
        return holiday_in_season(self.today)

    def set_holiday(self, mode):
        """mode: True/False (from a toggle) or 'auto'/'on'/'off'."""
        if mode is True:        # back to "auto" when the season would have it on anyway, so it ends by itself
            mode = "auto" if holiday_in_season(self.today) else "on"
        elif mode is False:
            mode = "off" if holiday_in_season(self.today) else "auto"
        self.settings["holiday_event"] = mode if mode in ("auto", "on", "off") else "auto"
        save_settings({"holiday_event": _HOL_TO_JSON[self.settings["holiday_event"]]}, self.base_dir)
        self.bag = []                      # rebuild the playlist with or without the carols
        cur = self.current()
        if cur is not None and cur.track.get("role") == "holiday" and not self.holiday_on():
            self.skip()
        return self.holiday_on()

    def set_volume(self, v, persist=True):
        self.settings["music_volume"] = round(max(0.0, min(1.0, float(v))), 3)
        if self.settings["music_volume"] > 0.0:
            self.settings["music_muted"] = False
        if persist:
            save_settings({"music_volume": self.settings["music_volume"], "music_muted": self.settings["music_muted"]},
                          self.base_dir)
        self._apply_volumes()
        return self.settings["music_volume"]

    def toggle_mute(self, persist=True):
        self.settings["music_muted"] = not self.settings["music_muted"]
        if persist:
            save_settings({"music_muted": self.settings["music_muted"]}, self.base_dir)
        self._apply_volumes()
        return self.settings["music_muted"]

    def set_shuffle(self, on):
        self.settings["music_shuffle"] = bool(on)
        save_settings({"music_shuffle": self.settings["music_shuffle"]}, self.base_dir)
        self.bag = []

    # ---------------------------------------------------------------- playlist
    def pool(self):
        if self.context == "title":
            p = [t for t in self.tracks if t.get("role") == "title"]
            if self.holiday_on():
                p += [t for t in self.tracks if t.get("role") == "holiday"][:1]
            return p
        p = []
        for t in self.tracks:
            role, tags = t.get("role"), set(t.get("tags") or ())
            if role == "board":
                if "nightmarket" in tags and "nightmarket" not in self.expansions:
                    continue
                if "tension" in tags and self.act < 3:
                    continue
                p.append(t)
            elif role == "holiday" and self.holiday_on():
                p.append(t)
        return p

    def _next_track(self):
        pool = self.pool()
        if not pool:
            return None
        if self.context == "title":
            hol = [t for t in pool if t.get("role") == "holiday"]
            # on the title screen the theme plays; in the holiday season every other loop is a carol
            if hol and self.last_id == pool[0]["id"]:
                return hol[0]
            return pool[0]
        if not self.settings.get("music_shuffle", True):
            ids = [t["id"] for t in pool]
            i = (ids.index(self.last_id) + 1) % len(ids) if self.last_id in ids else 0
            return pool[i]
        self.bag = [t for t in self.bag if t in pool]
        if not self.bag:
            own = [t for t in pool if t.get("role") != "holiday"]
            hol = [t for t in pool if t.get("role") == "holiday"]
            self.rng.shuffle(own)
            self.rng.shuffle(hol)
            # spread the carols out between the GRINDLINE tunes instead of letting them bunch up
            gaps = {}
            inner = max(1, len(own) - 1)                       # gaps between two tunes, never at either end
            for k, t in enumerate(hol):
                g = 1 + int((k + 1) * inner / float(len(hol) + 1)) if len(own) > 1 else len(own)
                gaps.setdefault(min(g, len(own)), []).append(t)
            self.bag = []
            for i, t in enumerate(own):
                self.bag.extend(gaps.get(i, []))
                self.bag.append(t)
            self.bag.extend(gaps.get(len(own), []))
            if len(self.bag) > 1 and self.bag[0]["id"] == self.last_id:
                self.bag.append(self.bag.pop(0))
            if not self._board_started:
                # a season opens on a GRINDLINE tune; the carols come later in the rotation
                own = [t for t in self.bag if t.get("role") == "board"]
                if own and self.bag[0].get("role") != "board":
                    self.bag.remove(own[0])
                    self.bag.insert(0, own[0])
        self._board_started = True
        return self.bag.pop(0)

    def current(self):
        live = [v for v in self.voices if v.target > 0.0]
        return live[-1] if live else None

    def now_playing(self):
        cur = self.current()
        return cur.track.get("title", cur.track.get("id")) if cur is not None else ""

    # ---------------------------------------------------------------- control
    def set_context(self, context, act=None, expansions=None):
        changed = context != self.context
        self.context = context
        if act is not None:
            if (int(act) >= 3) != (self.act >= 3):
                self.bag = []
            self.act = int(act)
        if expansions is not None:
            ex = set(expansions)
            if ex != self.expansions:
                self.bag = []
            self.expansions = ex
        if changed:
            self.bag = []
            if context == "title":
                self._board_started = False
            self._start(self._next_track())

    def skip(self):
        self._start(self._next_track())

    def _start(self, track):
        for v in self.voices:
            v.target = 0.0
        if track is None:
            return None
        snd = None
        if self._load_sound is not None:
            try:
                snd = self._load_sound(track["path"])
            except Exception:
                snd = None
        v = _Voice(track, snd, self.clock)
        self.voices.append(v)
        self.last_id = track["id"]
        self.history.append((round(self.clock, 2), track["id"]))
        if snd is not None:
            try:
                snd.setLoop(self.context == "title" and len(self.pool()) == 1)
                snd.setVolume(0.0)
                snd.play()
            except Exception:
                v.sound = None
        return v

    def target_gain(self):
        s = self.settings
        if s.get("music_muted") or s.get("music_volume", 0) <= 0:
            return 0.0
        return float(s["music_volume"]) * (1.0 - (1.0 - DUCK_LEVEL) * self.duck)

    def _apply_volumes(self):
        g = self.target_gain()
        for v in self.voices:
            if v.sound is not None:
                try:
                    v.sound.setVolume(g * v.level)
                except Exception:
                    pass

    def set_duck(self, on):
        self.duck_target = 1.0 if on else 0.0

    def update(self, dt):
        dt = max(0.0, min(0.5, float(dt)))
        self.clock += dt
        if not self.voices and self.context:
            self._start(self._next_track())
        step = dt / CROSSFADE_S
        self.duck += max(-dt * 2.5, min(dt * 2.5, self.duck_target - self.duck))
        keep = []
        for v in self.voices:
            if v.level < v.target:
                v.level = min(v.target, v.level + step)
            elif v.level > v.target:
                v.level = max(v.target, v.level - step)
            if v.target <= 0.0 and v.level <= 0.0:
                if v.sound is not None:
                    try:
                        v.sound.stop()
                    except Exception:
                        pass
                continue
            keep.append(v)
        self.voices = keep
        self._apply_volumes()
        cur = self.current()
        if cur is not None:
            looping = self.context == "title" and cur.track.get("role") == "title" and len(self.pool()) == 1
            played = self.clock - cur.started
            if not looping and played >= cur.length - CROSSFADE_S:
                self._start(self._next_track())
            elif cur.sound is not None and not looping and played > 2.0:
                try:
                    if int(cur.sound.status()) == 1:      # AudioSound.READY: it finished on its own
                        self._start(self._next_track())
                except Exception:
                    pass
        return self.now_playing()

    def stop_all(self):
        for v in self.voices:
            if v.sound is not None:
                try:
                    v.sound.stop()
                except Exception:
                    pass
        self.voices = []

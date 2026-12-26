#!/usr/bin/env python3
"""GRINDLINE 0.7.15 / 0.7.13.3 Direct Windows OpenAL Background Music Player (P0_GEM-302 #4).

Fixes all 3 Windows music root causes:
  1. Loads .ogg tracks directly via Panda3D's native OpenAL musicManager / sfxManagerList[0]
     using Filename.fromOsSpecific(os.path.abspath(path)) — bypassing ursina.Audio's broken
     Windows drive-letter Path.glob() crash and NinthLamp3D KIT_ROOT asset_folder override!
  2. Removes 'm' from mute hotkeys so 'M' stays exclusively Street/Board View (and auto-heals
     any stale accidental music_muted=True in saves/audio_settings.json when main SFX is unmuted).
  3. Wraps toggle_audio_mute and set_audio_volume in install(g) so the top-bar Sound button,
     volume slider, and 'U' key control both SFX and Music smoothly together!
"""
from __future__ import annotations

import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MUSIC_DIR = os.path.join(HERE, "audio", "music")
SETTINGS_PATH = os.path.join(HERE, "saves", "audio_settings.json")
MAIN_SETTINGS_PATH = os.path.join(HERE, "grindline_settings.json")
HEADLESS_FLAGS = frozenset({"--auto", "--bot", "--shot", "--shot-suite", "--shot-hand", "--parity-only", "--no-setup", "--no-audio"})

DEFAULT_TITLE_TRACK = "title_good_morning_crosstown.ogg"
DEFAULT_MUSIC_VOLUME = 0.45
DUCK_FACTOR = 0.40


def should_silence_music(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    for a in args:
        low = str(a).strip().lower()
        if low in HEADLESS_FLAGS or low.startswith("--shot") or low == "--mute":
            return True
    return False


def _candidate_music_dirs(music_dir=None):
    out = []
    for cand in (
        music_dir,
        MUSIC_DIR,
        os.path.join(HERE, "Grindline", "audio", "music"),
        r"G:\My Drive\#SS\Drops\Audio\GRINDLINE\music_v1",
        r"G:\#SS\Drops\Audio\GRINDLINE\music_v1",
        os.path.expanduser(r"~\Google Drive\My Drive\#SS\Drops\Audio\GRINDLINE\music_v1"),
        os.path.expanduser(r"~\My Drive\#SS\Drops\Audio\GRINDLINE\music_v1"),
    ):
        if cand and os.path.isdir(cand) and cand not in out:
            out.append(cand)
    return out


def load_audio_settings(path=None):
    sp = path or SETTINGS_PATH
    base = {"music_volume": DEFAULT_MUSIC_VOLUME, "music_muted": False, "sfx_volume": 0.70, "sfx_muted": False}
    if os.path.isfile(sp):
        try:
            with open(sp, "r", encoding="utf-8") as fh:
                doc = json.load(fh)
            if isinstance(doc, dict):
                base.update(doc)
        except Exception:
            pass
    # Heal accidental 'M' (Board View) mute from 0.7.13.2 if main grindline_settings.json is unmuted!
    if base.get("music_muted") and not base.get("mute_synced_0713_3"):
        main_muted = False
        if os.path.isfile(MAIN_SETTINGS_PATH):
            try:
                with open(MAIN_SETTINGS_PATH, "r", encoding="utf-8") as fh:
                    mdoc = json.load(fh) or {}
                main_muted = bool(mdoc.get("audio_muted", mdoc.get("muted", False)))
            except Exception:
                main_muted = False
        if not main_muted:
            base["music_muted"] = False
            base["mute_synced_0713_3"] = True
            try:
                os.makedirs(os.path.dirname(sp), exist_ok=True)
                with open(sp, "w", encoding="utf-8") as fh:
                    json.dump(base, fh, indent=2)
            except Exception:
                pass
    return base


def save_audio_settings(updates, path=None):
    sp = path or SETTINGS_PATH
    cur = load_audio_settings(sp)
    cur["mute_synced_0713_3"] = True
    cur.update(updates or {})
    try:
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        with open(sp, "w", encoding="utf-8") as fh:
            json.dump(cur, fh, indent=2)
        return True
    except Exception:
        return False


def discover_music_tracks(music_dir=None):
    out = {"title": [], "board": [], "holiday": [], "all": [], "source_dir": None}
    dirs = _candidate_music_dirs(music_dir) if music_dir is None else ([music_dir] if os.path.isdir(music_dir) else [])
    mdir = next((d for d in dirs if any(fn.lower().endswith(".ogg") for fn in os.listdir(d))), None)
    if not mdir:
        return out
    out["source_dir"] = mdir
    manifest_p = os.path.join(mdir, "music_manifest.json")
    manifest_files = []
    if os.path.isfile(manifest_p):
        try:
            with open(manifest_p, "r", encoding="utf-8") as fh:
                mdoc = json.load(fh) or {}
            for item in (mdoc.get("tracks") or []):
                fn = item.get("file") if isinstance(item, dict) else str(item)
                if fn:
                    manifest_files.append(fn)
        except Exception:
            pass
    disk_files = [fn for fn in sorted(os.listdir(mdir)) if fn.lower().endswith(".ogg") and "_ARCHIVED" not in fn]
    ordered = list(dict.fromkeys([f for f in manifest_files if f in disk_files] + disk_files))
    for fn in ordered:
        full = os.path.abspath(os.path.join(mdir, fn))
        low = fn.lower()
        out["all"].append(full)
        if low.startswith("title_") or low == DEFAULT_TITLE_TRACK:
            out["title"].append(full)
        elif low.startswith("holiday_"):
            out["holiday"].append(full)
        else:
            out["board"].append(full)
    return out


class MusicController:
    def __init__(self, music_dir=None, settings_path=None, argv=None, rng_seed=None):
        self.music_dir = music_dir
        self.settings_path = settings_path or SETTINGS_PATH
        self.silenced = should_silence_music(argv)
        self.tracks = discover_music_tracks(self.music_dir)
        st = load_audio_settings(self.settings_path)
        self.volume = max(0.0, min(1.0, float(st.get("music_volume", DEFAULT_MUSIC_VOLUME))))
        self.muted = bool(st.get("music_muted", False))
        self.ducked = False
        self.mode = "idle"
        self.holiday_on = False
        self.rng = random.Random(rng_seed)
        self.playlist = []
        self.playlist_idx = 0
        self.current_track = None
        self._sound = None
        self._mgr = None
        self._logged_err = False

    def effective_volume(self):
        if self.silenced or self.muted:
            return 0.0
        return round(self.volume * (DUCK_FACTOR if self.ducked else 1.0), 4)

    def _get_panda_mgr(self):
        if self._mgr is not None:
            return self._mgr
        try:
            from ursina import application
            base = getattr(application, "base", None)
            if base is not None:
                try:
                    base.enableMusic(True)
                except Exception:
                    pass
                mgr = getattr(base, "musicManager", None)
                if mgr is None and getattr(base, "sfxManagerList", None):
                    mgr = base.sfxManagerList[0]
                if mgr is not None:
                    try:
                        mgr.setVolume(1.0)
                    except Exception:
                        pass
                    self._mgr = mgr
        except Exception:
            self._mgr = None
        return self._mgr

    def _apply_volume(self):
        if self._sound is not None:
            ev = self.effective_volume()
            try:
                if hasattr(self._sound, "setVolume"):
                    self._sound.setVolume(ev)
                else:
                    self._sound.volume = ev
            except Exception:
                pass

    def _stop_current(self):
        if self._sound is not None:
            try:
                self._sound.stop()
            except Exception:
                pass
            self._sound = None

    def _is_playing(self):
        s = self._sound
        if s is None:
            return False
        try:
            if hasattr(s, "status") and callable(s.status):
                playing_const = getattr(s, "PLAYING", 2)
                return s.status() == playing_const
            return bool(getattr(s, "playing", False))
        except Exception:
            return False

    def _play_file(self, path, loop=False):
        self.current_track = path
        if self.silenced or not path or not os.path.isfile(path):
            return False
        self._stop_current()
        # Primary Windows-safe loader: Panda3D native OpenAL AudioManager + Filename.fromOsSpecific!
        try:
            from panda3d.core import Filename
            mgr = self._get_panda_mgr()
            if mgr is not None:
                p_fn = Filename.fromOsSpecific(os.path.abspath(path))
                p_fn.makeTrueCase()
                snd = mgr.getSound(p_fn)
                if snd is not None:
                    snd.setLoop(bool(loop))
                    snd.setVolume(self.effective_volume())
                    snd.play()
                    self._sound = snd
                    return True
        except Exception as exc:
            if not self._logged_err:
                self._logged_err = True
                print(f"[music] OpenAL warning for {os.path.basename(path)}: {exc}", flush=True)
        return False

    def build_board_playlist(self, holiday_on=False):
        self.holiday_on = bool(holiday_on)
        board = list(self.tracks.get("board") or [])
        hol = list(self.tracks.get("holiday") or []) if self.holiday_on else []
        self.rng.shuffle(board)
        if hol:
            self.rng.shuffle(hol)
            merged = []
            hi = 0
            for idx, tr in enumerate(board):
                merged.append(tr)
                if (idx + 1) % 2 == 0 and hi < len(hol):
                    merged.append(hol[hi])
                    hi += 1
            while hi < len(hol):
                merged.append(hol[hi])
                hi += 1
            self.playlist = merged
        else:
            self.playlist = board
        self.playlist_idx = 0
        return list(self.playlist)

    def start_title(self):
        if not self.tracks.get("all"):
            self.tracks = discover_music_tracks(self.music_dir)
        self.mode = "title"
        tlist = self.tracks.get("title") or self.tracks.get("board") or []
        if not tlist:
            if not self.silenced and not self._logged_err:
                self._logged_err = True
                print(f"[music] 0 .ogg tracks found in {MUSIC_DIR} (run Install-Game.cmd / tools/fetch_art.py).", flush=True)
            return False
        return self._play_file(tlist[0], loop=True)

    def start_board(self, holiday_on=False):
        if not self.tracks.get("all"):
            self.tracks = discover_music_tracks(self.music_dir)
        if self.mode == "board" and bool(holiday_on) == self.holiday_on and self._sound is not None:
            return True
        self.mode = "board"
        pl = self.build_board_playlist(holiday_on=holiday_on)
        if not pl:
            return False
        return self._play_file(pl[0], loop=(len(pl) == 1))

    def next_track(self):
        if self.mode != "board" or not self.playlist:
            return False
        self.playlist_idx = (self.playlist_idx + 1) % len(self.playlist)
        return self._play_file(self.playlist[self.playlist_idx], loop=(len(self.playlist) == 1))

    def set_ducked(self, ducked):
        d = bool(ducked)
        if d != self.ducked:
            self.ducked = d
            self._apply_volume()

    def set_muted(self, muted, persist=True):
        self.muted = bool(muted)
        self._apply_volume()
        if not self.muted and self._sound is None and not self.silenced:
            if self.mode == "board":
                self.mode = "idle"
                self.start_board(self.holiday_on)
            else:
                self.start_title()
        if persist:
            save_audio_settings({"music_muted": self.muted}, self.settings_path)
        return self.muted

    def toggle_mute(self, persist=True):
        return self.set_muted(not self.muted, persist=persist)

    def set_volume(self, vol, persist=True):
        self.volume = max(0.0, min(1.0, float(vol)))
        self._apply_volume()
        if persist:
            save_audio_settings({"music_volume": round(self.volume, 3)}, self.settings_path)
        return self.volume

    def tick(self, g=None):
        if self.silenced:
            return
        if isinstance(g, dict):
            ls = g.get("LATEST_STATE") or {}
            duck = bool(
                ls.get("waiting_herald")
                or ls.get("waiting_cutin")
                or (g.get("herald_paper_root") is not None and getattr(g["herald_paper_root"], "enabled", False))
                or (g.get("cutin_root") is not None and getattr(g["cutin_root"], "enabled", False))
            )
            self.set_ducked(duck)

            gp = g.get("gp")
            me = gp.PLAY.get("me") if (gp is not None and hasattr(gp, "PLAY") and isinstance(gp.PLAY, dict)) else None
            hol_on = False
            try:
                import grindline_travellers as _gt
                hol_on = bool(_gt.holiday_event_enabled())
            except Exception:
                hol_on = False

            if me is not None and (self.mode != "board" or hol_on != self.holiday_on):
                self.start_board(holiday_on=hol_on)
            elif me is None and self.mode == "idle":
                self.start_title()

        if self.mode == "board" and len(self.playlist) > 1 and self._sound is not None:
            if not self._is_playing():
                self.next_track()


def install(g):
    mc = g.get("MUSIC_0713")
    if mc is None:
        # Sync initial mute/volume cleanly with grindline3d's main AUDIO object if present
        mc = MusicController()
        au = g.get("AUDIO")
        if au is not None:
            mc.muted = bool(getattr(au, "muted", mc.muted))
        g["MUSIC_0713"] = mc

    # 0.7.16 (GEM-613 item 17): the title music starts from the main loop's first moments, not from the start-up
    # code. On 12-21 a Windows start-up was seen stuck on the loading screen; whatever a sound device does, the
    # window is now up and answering before any music file is opened.
    def _start_title_music():
        try:
            import grindline_bootlog as _bl
            _bl.mark("music: opening the title track")
        except Exception:
            pass
        mc.start_title()
    try:
        from ursina import invoke
        invoke(_start_title_music, delay=0.6)
    except Exception:
        _start_title_music()

    # Hook grindline3d's top-bar Sound button & volume slider (and 'U' key!) so SFX + Music move together!
    orig_toggle = g.get("toggle_audio_mute")
    if callable(orig_toggle) and not getattr(orig_toggle, "_music0713_3", False):
        def _synced_toggle(persist=True, show_toast=True):
            res = orig_toggle(persist=persist, show_toast=show_toast)
            au = g.get("AUDIO")
            target_m = bool(getattr(au, "muted", not mc.muted)) if au is not None else (not mc.muted)
            mc.set_muted(target_m, persist=persist)
            return res
        _synced_toggle._music0713_3 = True
        g["toggle_audio_mute"] = _synced_toggle
        # Re-bind mute_btn if present
        mb = g.get("mute_btn")
        if mb is not None:
            try:
                from ursina import Func
                mb.on_click = Func(_synced_toggle, True, True)
            except Exception:
                pass

    orig_set_vol = g.get("set_audio_volume")
    if callable(orig_set_vol) and not getattr(orig_set_vol, "_music0713_3", False):
        def _synced_vol(vol, persist=True, preview_sfx=False, auto_unmute=True):
            res = orig_set_vol(vol, persist=persist, preview_sfx=preview_sfx, auto_unmute=auto_unmute)
            au = g.get("AUDIO")
            v_eff = float(getattr(au, "volume", vol)) if au is not None else float(vol)
            mc.set_volume(min(1.0, max(0.0, v_eff * 0.65)), persist=persist)
            if auto_unmute and v_eff > 0.0 and au is not None and not getattr(au, "muted", False):
                mc.set_muted(False, persist=persist)
            return res
        _synced_vol._music0713_3 = True
        g["set_audio_volume"] = _synced_vol

    orig_update = g.get("update")
    if callable(orig_update) and not getattr(orig_update, "_music0713", False):
        def _upd(*a, **kw):
            mc.tick(g)
            return orig_update(*a, **kw)
        _upd._music0713 = True
        g["update"] = _upd

    # NOTE: 'm' is NEVER intercepted here — 'M' belongs strictly to Street/Board View!
    # If AUDIO is None, 'u' still toggles music mute cleanly.
    orig_input = g.get("input")
    if callable(orig_input) and not getattr(orig_input, "_music0713", False):
        def _inp(key, *a, **kw):
            ls = g.get("LATEST_STATE") or {}
            if str(key or "") == "u" and not ls.get("heart_text_active") and g.get("AUDIO") is None:
                now_m = mc.toggle_mute(persist=True)
                toast = g.get("show_action_toast")
                if callable(toast):
                    toast("Music muted [U]" if now_m else "Music on [U]", 1.6)
                return
            return orig_input(key, *a, **kw)
        _inp._music0713 = True
        g["input"] = _inp
    return True

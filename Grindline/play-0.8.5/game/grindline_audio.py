"""Pure-Python synthesized WAV sound effects & persisted audio settings for GRINDLINE 3D (P2 GEM-25).

Zero external network calls, zero third-party audio files, zero third-party DSP dependencies.
Uses only Python stdlib (`wave`, `struct`, `math`, `random`, `json`, `os`, `tempfile`, `time`)
plus Panda3D's built-in SFX manager when running under Ursina (with safe NullAudio / headless
telemetry and optional stdlib `winsound` fallback on Windows 10/11).

All waveform noise textures use an isolated local `random.Random` instance so game/bot RNGs
are never touched.
"""

from __future__ import annotations

import json
import math
import os
import random
import struct
import sys
import tempfile
import time
import wave

SAMPLE_RATE = 44100
DEFAULT_VOLUME = 0.70
DEFAULT_MUTED = False
SETTINGS_FILENAME = "grindline_settings.json"
CACHE_DIR_NAME = "grindline_audio_cache_v1"

# Relative per-cue balance multipliers so subtle UI ticks never overpower chimes/clinks.
CUE_GAINS = {
    "card_hover": 0.34,
    "card_play": 0.68,
    "payday": 0.72,
    "herald_thump": 0.78,
    "overtime_chime": 0.70,
    "bodega_purr": 0.80,
    "dice_roll": 0.62,
    "walk_step": 0.36,
    "cutin_alert": 0.68,
    "ui_click": 0.42,
    "district_jingle": 0.58,   # 0.7.4: welcome-to-the-district chime (original four-note phrase)
}

CUE_NAMES = tuple(CUE_GAINS.keys())


def _clamp_sample(val: float) -> int:
    iv = int(round(val * 32000.0))
    if iv > 32767:
        return 32767
    if iv < -32768:
        return -32768
    return iv


def _fade_env(i: int, n: int, attack_s: float = 0.004, release_s: float = 0.012) -> float:
    t = i / SAMPLE_RATE
    tot = n / SAMPLE_RATE
    env = 1.0
    if attack_s > 0.0 and t < attack_s:
        u = t / attack_s
        env *= 0.5 * (1.0 - math.cos(math.pi * u))
    if release_s > 0.0 and (tot - t) < release_s:
        u = max(0.0, (tot - t) / release_s)
        env *= 0.5 * (1.0 - math.cos(math.pi * u))
    return env


def _synth_samples(cue_id: str) -> list[float]:
    """Generate normalized mono [-1.0, 1.0] float samples for `cue_id` deterministically."""
    rng = random.Random(20261218 ^ (sum(ord(ch) * (k + 1) for k, ch in enumerate(cue_id))))

    if cue_id == "card_hover":
        dur = 0.036
        n = int(SAMPLE_RATE * dur)
        out = []
        phase = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            freq = 1420.0 - 560.0 * (t / dur)
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            decay = math.exp(-t * 95.0)
            click = (rng.random() * 2.0 - 1.0) * math.exp(-t * 260.0) * 0.25
            s = (math.sin(phase) * 0.65 + math.sin(phase * 2.05) * 0.18) * decay + click
            out.append(s * _fade_env(i, n, 0.002, 0.008))
        return out

    if cue_id == "card_play":
        dur = 0.130
        n = int(SAMPLE_RATE * dur)
        out = []
        ph1 = 0.0
        lp_noise = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            freq = 172.0 - 94.0 * min(1.0, t / 0.070)
            ph1 += 2.0 * math.pi * freq / SAMPLE_RATE
            body = math.sin(ph1) * math.exp(-t * 38.0) * 0.72
            raw = rng.random() * 2.0 - 1.0
            lp_noise = lp_noise * 0.45 + raw * 0.55
            snap1 = lp_noise * math.exp(-t * 145.0) * 0.55
            t2 = t - 0.018
            snap2 = (math.sin(2.0 * math.pi * 680.0 * t2) * 0.32 + raw * 0.28) * math.exp(-t2 * 130.0) if t2 >= 0.0 else 0.0
            s = (body + snap1 + snap2) * _fade_env(i, n, 0.002, 0.018)
            out.append(max(-0.95, min(0.95, s)))
        return out

    if cue_id == "payday":
        dur = 0.380
        n = int(SAMPLE_RATE * dur)
        out = []
        for i in range(n):
            t = i / SAMPLE_RATE
            # First coin chime (E6 + B6 shimmer)
            c1 = (
                0.55 * math.sin(2.0 * math.pi * 1318.51 * t)
                + 0.25 * math.sin(2.0 * math.pi * 1975.53 * t)
                + 0.12 * math.sin(2.0 * math.pi * 3951.07 * t)
            ) * math.exp(-t * 14.0)
            # Second coin bounce at 72ms (E7 + B7)
            t2 = t - 0.072
            c2 = 0.0
            if t2 >= 0.0:
                c2 = (
                    0.50 * math.sin(2.0 * math.pi * 2637.02 * t2)
                    + 0.22 * math.sin(2.0 * math.pi * 3951.07 * t2)
                    + 0.10 * math.sin(2.0 * math.pi * 1318.51 * t2)
                ) * math.exp(-t2 * 11.5)
            s = (c1 + c2) * 0.72 * _fade_env(i, n, 0.003, 0.045)
            out.append(max(-0.95, min(0.95, s)))
        return out

    if cue_id == "herald_thump":
        dur = 0.250
        n = int(SAMPLE_RATE * dur)
        out = []
        ph = 0.0
        lp = 0.0
        prev = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            # Heavy folded-paper thump onto porch/table
            freq = 114.0 - 70.0 * min(1.0, t / 0.085)
            ph += 2.0 * math.pi * freq / SAMPLE_RATE
            thump = (math.sin(ph) * 0.78 + math.sin(ph * 1.9) * 0.18) * math.exp(-t * 22.0)
            # Crisp newsprint rustle burst
            raw = rng.random() * 2.0 - 1.0
            lp = lp * 0.65 + raw * 0.35
            hp = lp - prev
            prev = lp
            rustle = hp * math.exp(-t * 28.0) * 0.65
            t_fold = t - 0.045
            fold = (lp * math.exp(-t_fold * 38.0) * 0.24) if t_fold >= 0.0 else 0.0
            s = (thump + rustle + fold) * _fade_env(i, n, 0.003, 0.032)
            out.append(max(-0.95, min(0.95, s)))
        return out

    if cue_id == "overtime_chime":
        dur = 0.430
        n = int(SAMPLE_RATE * dur)
        out = []
        for i in range(n):
            t = i / SAMPLE_RATE
            # Gentle amber warning interval: A4 (440 Hz) -> F4 (349.23 Hz)
            t1 = t
            n1 = (
                0.60 * math.sin(2.0 * math.pi * 440.0 * t1)
                + 0.22 * math.sin(2.0 * math.pi * 880.0 * t1)
                + 0.08 * math.sin(2.0 * math.pi * 1320.0 * t1)
            ) * math.exp(-t1 * 8.5)
            t2 = t - 0.155
            n2 = 0.0
            if t2 >= 0.0:
                n2 = (
                    0.56 * math.sin(2.0 * math.pi * 349.23 * t2)
                    + 0.20 * math.sin(2.0 * math.pi * 698.46 * t2)
                    + 0.08 * math.sin(2.0 * math.pi * 1047.69 * t2)
                ) * math.exp(-t2 * 7.5)
            s = (n1 + n2) * 0.68 * _fade_env(i, n, 0.005, 0.055)
            out.append(max(-0.95, min(0.95, s)))
        return out

    if cue_id == "bodega_purr":
        dur = 0.680
        n = int(SAMPLE_RATE * dur)
        out = []
        lp_breath = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            # Cozy 26 Hz feline purr modulation pulse (1.5 gentle breath swells over 0.68s)
            purr_mod = 0.50 + 0.50 * math.sin(2.0 * math.pi * 25.5 * t)
            breath_swell = 0.55 + 0.45 * math.sin(2.0 * math.pi * 1.45 * t - 0.6)
            carrier = (
                0.56 * math.sin(2.0 * math.pi * 56.0 * t)
                + 0.30 * math.sin(2.0 * math.pi * 112.0 * t)
                + 0.16 * math.sin(2.0 * math.pi * 168.0 * t)
                + 0.08 * math.sin(2.0 * math.pi * 224.0 * t)
            )
            raw = rng.random() * 2.0 - 1.0
            lp_breath = lp_breath * 0.88 + raw * 0.12
            s = (carrier * (0.35 + 0.65 * purr_mod) + lp_breath * 0.22 * purr_mod) * breath_swell
            s *= 0.78 * _fade_env(i, n, 0.070, 0.180)
            out.append(max(-0.95, min(0.95, s)))
        return out

    if cue_id == "dice_roll":
        dur = 0.215
        n = int(SAMPLE_RATE * dur)
        out = [0.0] * n
        for hit_t, f0, amp in ((0.0, 580.0, 0.65), (0.062, 710.0, 0.52), (0.128, 640.0, 0.38)):
            start = int(hit_t * SAMPLE_RATE)
            for j in range(int(0.055 * SAMPLE_RATE)):
                idx = start + j
                if idx >= n:
                    break
                tj = j / SAMPLE_RATE
                tap = (math.sin(2.0 * math.pi * f0 * tj) * 0.55 + math.sin(2.0 * math.pi * (f0 * 1.62) * tj) * 0.25)
                noise = (rng.random() * 2.0 - 1.0) * 0.22
                out[idx] += (tap + noise) * amp * math.exp(-tj * 95.0)
        return [max(-0.95, min(0.95, out[i] * _fade_env(i, n, 0.002, 0.015))) for i in range(n)]

    if cue_id == "walk_step":
        dur = 0.046
        n = int(SAMPLE_RATE * dur)
        out = []
        ph = 0.0
        for i in range(n):
            t = i / SAMPLE_RATE
            freq = 310.0 - 140.0 * (t / dur)
            ph += 2.0 * math.pi * freq / SAMPLE_RATE
            s = (math.sin(ph) * 0.72 + (rng.random() * 2.0 - 1.0) * 0.15) * math.exp(-t * 80.0)
            out.append(s * _fade_env(i, n, 0.002, 0.010))
        return out

    if cue_id == "cutin_alert":
        dur = 0.280
        n = int(SAMPLE_RATE * dur)
        out = []
        for i in range(n):
            t = i / SAMPLE_RATE
            p1 = (0.55 * math.sin(2.0 * math.pi * 523.25 * t) + 0.25 * math.sin(2.0 * math.pi * 1046.5 * t)) * math.exp(-t * 18.0)
            t2 = t - 0.078
            p2 = 0.0
            if t2 >= 0.0:
                p2 = (0.52 * math.sin(2.0 * math.pi * 783.99 * t2) + 0.24 * math.sin(2.0 * math.pi * 1567.98 * t2)) * math.exp(-t2 * 14.0)
            s = (p1 + p2) * 0.68 * _fade_env(i, n, 0.003, 0.030)
            out.append(max(-0.95, min(0.95, s)))
        return out

    if cue_id == "district_jingle":
        # four soft bell notes rising then settling (C5 E5 G5 E5), each with a gentle octave shimmer
        notes = [(0.00, 523.25), (0.13, 659.25), (0.26, 783.99), (0.42, 659.25)]
        dur = 0.95
        n = int(SAMPLE_RATE * dur)
        out = []
        for i in range(n):
            t = i / SAMPLE_RATE
            s = 0.0
            for t0, f in notes:
                u = t - t0
                if u >= 0.0:
                    s += (0.42 * math.sin(2.0 * math.pi * f * u) + 0.14 * math.sin(2.0 * math.pi * f * 2.0 * u)) * math.exp(-u * 6.5)
            out.append(max(-0.95, min(0.95, s * 0.8 * _fade_env(i, n, 0.004, 0.060))))
        return out

    # Fallback / ui_click
    dur = 0.038
    n = int(SAMPLE_RATE * dur)
    out = []
    ph = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 960.0 - 340.0 * (t / dur)
        ph += 2.0 * math.pi * freq / SAMPLE_RATE
        s = math.sin(ph) * math.exp(-t * 95.0) * 0.65 * _fade_env(i, n, 0.002, 0.008)
        out.append(s)
    return out


def _write_wav_if_needed(path: str, cue_id: str) -> str:
    if os.path.isfile(path) and os.path.getsize(path) >= 44:
        try:
            with open(path, "rb") as f:
                if f.read(4) == b"RIFF":
                    return path
        except OSError:
            pass
    samples = _synth_samples(cue_id)
    gain = float(CUE_GAINS.get(cue_id, 0.60))
    pcm = b"".join(struct.pack("<h", _clamp_sample(s * gain)) for s in samples)
    tmp_path = f"{path}.{os.getpid()}.tmp"
    with wave.open(tmp_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm)
    os.replace(tmp_path, path)
    return path


class GrindlineAudio:
    """Lightweight pure-Python WAV synthesizer & Panda3D SFX player with persisted settings."""

    def __init__(
        self,
        settings_dir: str | None = None,
        cache_dir: str | None = None,
        enabled: bool = True,
        cli_muted: bool = False,
        cli_volume: float | None = None,
    ):
        self.base_dir = os.path.abspath(settings_dir or os.path.dirname(os.path.abspath(__file__)))
        self.settings_path = os.path.join(self.base_dir, SETTINGS_FILENAME)
        self.fallback_settings_path = os.path.join(os.path.expanduser("~"), f".{SETTINGS_FILENAME}")
        self.cache_dir = cache_dir or os.path.join(tempfile.gettempdir(), CACHE_DIR_NAME)
        self.enabled = bool(enabled)

        self.muted = DEFAULT_MUTED
        self.volume = DEFAULT_VOLUME
        self.load_settings()

        if cli_muted:
            self.muted = True
        if cli_volume is not None:
            self.volume = self._clamp_vol(cli_volume)

        self.cue_paths: dict[str, str] = {}
        self._sounds: dict[str, object] = {}
        self._sfx_manager = None
        self._last_play_t: dict[str, float] = {}
        self.play_history: list[tuple[str, float, float]] = []

        self._ensure_cache_dir()
        self.prepare_all_cues()

    @staticmethod
    def _clamp_vol(vol: float) -> float:
        try:
            v = float(vol)
        except (TypeError, ValueError):
            return DEFAULT_VOLUME
        return round(max(0.0, min(1.0, v)), 3)

    def _ensure_cache_dir(self):
        try:
            os.makedirs(self.cache_dir, exist_ok=True)
        except OSError:
            alt = os.path.join(self.base_dir, ".audio_cache")
            os.makedirs(alt, exist_ok=True)
            self.cache_dir = alt

    def prepare_all_cues(self) -> dict[str, str]:
        for cid in CUE_NAMES:
            wav_p = os.path.join(self.cache_dir, f"{cid}.wav")
            self.cue_paths[cid] = _write_wav_if_needed(wav_p, cid)
        return dict(self.cue_paths)

    def verify_cues(self) -> dict[str, dict]:
        report = {}
        for cid in CUE_NAMES:
            p = self.cue_paths.get(cid)
            info = {"path": p, "exists": bool(p and os.path.isfile(p)), "valid_wav": False, "bytes": 0, "duration_ms": 0.0}
            if info["exists"]:
                info["bytes"] = os.path.getsize(p)
                try:
                    with wave.open(p, "rb") as wf:
                        nch = wf.getnchannels()
                        sw = wf.getsampwidth()
                        fr = wf.getframerate()
                        nf = wf.getnframes()
                        raw = wf.readframes(nf)
                    peaks = [abs(struct.unpack("<h", raw[k:k + 2])[0]) for k in range(0, len(raw) - 1, 2)]
                    info["valid_wav"] = (nch == 1 and sw == 2 and fr == SAMPLE_RATE and nf > 0 and max(peaks, default=0) > 0)
                    info["duration_ms"] = round((nf / fr) * 1000.0, 1) if fr else 0.0
                    info["peak_pcm"] = max(peaks, default=0)
                except Exception as exc:
                    info["error"] = str(exc)
            report[cid] = info
        return report

    def load_settings(self) -> dict:
        for path in (self.settings_path, self.fallback_settings_path):
            if os.path.isfile(path):
                try:
                    with open(path, encoding="utf-8") as f:
                        d = json.load(f)
                    if isinstance(d, dict):
                        self.muted = bool(d.get("audio_muted", DEFAULT_MUTED))
                        self.volume = self._clamp_vol(d.get("audio_volume", DEFAULT_VOLUME))
                        return {"audio_muted": self.muted, "audio_volume": self.volume, "path": path}
                except Exception:
                    pass
        self.muted = DEFAULT_MUTED
        self.volume = DEFAULT_VOLUME
        return {"audio_muted": self.muted, "audio_volume": self.volume, "path": None}

    def save_settings(self) -> str | None:
        payload = {
            "audio_muted": bool(self.muted),
            "audio_volume": self._clamp_vol(self.volume),
        }
        for path in (self.settings_path, self.fallback_settings_path):
            try:
                # 0.7.14: keep the other keys in the file (music volume, Holiday Event) instead of rewriting it
                merged = {}
                if os.path.isfile(path):
                    try:
                        with open(path, encoding="utf-8") as f:
                            merged = json.load(f)
                        if not isinstance(merged, dict):
                            merged = {}
                    except Exception:
                        merged = {}
                merged.update(payload)
                payload_out = merged
                tmp = f"{path}.{os.getpid()}.tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(payload_out, f, indent=2, sort_keys=True)
                    f.write("\n")
                os.replace(tmp, path)
                return path
            except OSError:
                continue
        return None

    def bind_panda_audio(self, sfx_manager):
        if sfx_manager is None:
            return
        self._sfx_manager = sfx_manager
        self._sounds.clear()

    def effective_volume(self) -> float:
        if (not self.enabled) or self.muted:
            return 0.0
        return self._clamp_vol(self.volume)

    def set_muted(self, muted: bool, persist: bool = True) -> bool:
        self.muted = bool(muted)
        if persist:
            self.save_settings()
        return self.muted

    def toggle_mute(self, persist: bool = True) -> bool:
        return self.set_muted(not self.muted, persist=persist)

    def set_volume(self, volume: float, persist: bool = True, auto_unmute: bool = True) -> float:
        self.volume = self._clamp_vol(volume)
        if auto_unmute and self.volume > 0.0 and self.muted:
            self.muted = False
        if persist:
            self.save_settings()
        return self.volume

    def _get_sound(self, cue_id: str):
        if cue_id in self._sounds:
            return self._sounds[cue_id]
        wav_p = self.cue_paths.get(cue_id)
        if not wav_p or not os.path.isfile(wav_p):
            return None
        mgr = self._sfx_manager
        if mgr is None:
            return None
        try:
            from panda3d.core import Filename
            snd = mgr.getSound(Filename.fromOsSpecific(os.path.abspath(wav_p)))
            self._sounds[cue_id] = snd
            return snd
        except Exception:
            return None

    def play(self, cue_id: str, pitch: float = 1.0, min_interval: float = 0.03) -> bool:
        if cue_id not in self.cue_paths:
            return False
        now = time.time()
        if min_interval > 0.0 and (now - self._last_play_t.get(cue_id, 0.0)) < min_interval:
            return False
        self._last_play_t[cue_id] = now

        eff_vol = self.effective_volume()
        self.play_history.append((cue_id, eff_vol, round(now, 4)))
        if len(self.play_history) > 128:
            del self.play_history[:-128]

        if eff_vol <= 0.0:
            return False

        mgr = self._sfx_manager
        if mgr is not None:
            snd = self._get_sound(cue_id)
            if snd is not None:
                try:
                    snd.setVolume(eff_vol)
                    if hasattr(snd, "setPlayRate"):
                        snd.setPlayRate(max(0.5, min(2.0, float(pitch))))
                    snd.play()
                    return True
                except Exception:
                    pass

        # Pure-stdlib Windows fallback if OpenAL manager is unavailable on a user's PC
        if sys.platform == "win32":
            try:
                import winsound
                wav_p = self.cue_paths.get(cue_id)
                if wav_p and os.path.isfile(wav_p):
                    winsound.PlaySound(wav_p, winsound.SND_FILENAME | winsound.SND_ASYNC)
                    return True
            except Exception:
                pass

        return False

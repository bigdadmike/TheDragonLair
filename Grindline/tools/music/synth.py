"""GRINDLINE music synth (GEM-235 / GEM-236): every sound in the game's music is made here, in code.

No samples, no sound fonts, no recordings: each instrument is a few sine waves and a little shaped noise,
written for GRINDLINE by Duet (Dec 2026). Uses numpy only. The scores live in songs.py; render.py turns
them into .ogg files with ffmpeg.

Instruments: a breathy kawaii flute (lead and harmony), a glockenspiel, a soft plucked ukulele/harp, a round
pizzicato bass, and gentle percussion (shaker, soft kick, finger snap, woodblock tick, sleigh bells).
"""
import math

import numpy as np

SR = 44100


def midi_to_hz(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


NOTE_BASE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def note_to_midi(name):
    """'C5' -> 72, 'F#4' -> 66, 'Bb5' -> 82."""
    n = name.strip()
    base = NOTE_BASE[n[0].upper()]
    i = 1
    acc = 0
    while i < len(n) and n[i] in "#b":
        acc += 1 if n[i] == "#" else -1
        i += 1
    octave = int(n[i:])
    return 12 * (octave + 1) + base + acc


# ---------------------------------------------------------------------------------------------
# shaped noise (made once, sliced per note)
# ---------------------------------------------------------------------------------------------
_NOISE = {}


def band_noise(kind, n, rng):
    """Noise with a fixed spectral shape, cut from a 6 s loop made by FFT filtering."""
    if kind not in _NOISE:
        L = SR * 6
        r = np.random.default_rng(7 + len(kind))
        x = r.standard_normal(L)
        X = np.fft.rfft(x)
        f = np.fft.rfftfreq(L, 1.0 / SR)
        if kind == "breath":            # soft hiss centred near 3 kHz, the air across the flute's lip
            shape = np.exp(-((np.log2(np.maximum(f, 1.0) / 3200.0)) ** 2) / (2 * 0.9 ** 2))
        elif kind == "shaker":          # bright high hiss
            shape = np.clip((f - 4000.0) / 3000.0, 0.0, 1.0) * np.exp(-np.maximum(f - 11000.0, 0.0) / 4000.0)
        elif kind == "snap":            # finger snap / clap body around 1.8-3 kHz
            shape = np.exp(-((np.log2(np.maximum(f, 1.0) / 2200.0)) ** 2) / (2 * 0.5 ** 2))
        elif kind == "rain":            # soft rain on a window, for the cafe track
            shape = np.exp(-((np.log2(np.maximum(f, 1.0) / 5000.0)) ** 2) / (2 * 1.3 ** 2))
        else:
            shape = np.ones_like(f)
        y = np.fft.irfft(X * shape, L)
        y /= (np.max(np.abs(y)) + 1e-9)
        _NOISE[kind] = y
    src = _NOISE[kind]
    start = int(rng.integers(0, len(src) - n - 1)) if n < len(src) - 1 else 0
    out = src[start:start + n]
    if len(out) < n:
        out = np.pad(out, (0, n - len(out)))
    return out


def _env_adsr(n, a, d, s, r, gate_n):
    """Attack/decay/sustain then release after gate_n samples (smooth raised-cosine edges)."""
    t = np.arange(n) / SR
    env = np.full(n, s, dtype=np.float64)
    a_n = max(1, int(a * SR))
    d_n = max(1, int(d * SR))
    env[:a_n] = 0.5 - 0.5 * np.cos(np.pi * np.arange(a_n) / a_n)
    if a_n < n:
        k = np.arange(min(d_n, n - a_n))
        env[a_n:a_n + len(k)] = 1.0 - (1.0 - s) * (k / d_n)
    g = min(gate_n, n)
    level = env[g - 1] if g > 0 else 0.0
    r_n = max(1, int(r * SR))
    rel = np.arange(n - g)
    env[g:] = level * np.clip(0.5 + 0.5 * np.cos(np.pi * np.minimum(rel / r_n, 1.0)), 0.0, 1.0)
    del t
    return env


# ---------------------------------------------------------------------------------------------
# instruments: each returns a mono float array starting at the note's onset
# ---------------------------------------------------------------------------------------------
def flute(midi, dur, vel=1.0, rng=None, stacc=False, bright=1.0):
    """A breathy, round flute: sine-heavy tone, a little chiff at the start, delayed vibrato."""
    rng = rng or np.random.default_rng(0)
    f0 = midi_to_hz(midi)
    gate = dur * (0.55 if stacc else 0.94)
    rel = 0.06 if stacc else 0.11
    n = int((gate + rel + 0.02) * SR)
    t = np.arange(n) / SR
    vib_on = np.clip((t - 0.16) / 0.25, 0.0, 1.0)
    vib = 1.0 + 0.0055 * vib_on * np.sin(2 * np.pi * 5.4 * t + rng.uniform(0, 6.28))
    scoop = 1.0 - 0.012 * np.exp(-t / 0.025)                    # lands from a hair under the note
    phase = 2 * np.pi * np.cumsum(f0 * vib * scoop) / SR
    tone = (np.sin(phase) + 0.20 * bright * np.sin(2 * phase + 0.3) + 0.075 * bright * np.sin(3 * phase + 1.1)
            + 0.025 * bright * np.sin(4 * phase))
    env = _env_adsr(n, 0.030 if not stacc else 0.012, 0.18, 0.86, rel, int(gate * SR))
    breath = band_noise("breath", n, rng)
    chiff = np.exp(-t / 0.035)
    sig = tone * env * (1.0 + 0.04 * vib_on * np.sin(2 * np.pi * 5.4 * t)) + breath * (0.045 * env + 0.10 * chiff * env)
    return sig * 0.55 * vel


def glock(midi, dur, vel=1.0, rng=None):
    """Glockenspiel / celesta: a bright bar with inharmonic partials that rings out."""
    f0 = midi_to_hz(midi)
    n = int(min(2.2, 0.6 + dur * 1.5) * SR)
    t = np.arange(n) / SR
    sig = (np.sin(2 * np.pi * f0 * t) * np.exp(-t * 2.6)
           + 0.32 * np.sin(2 * np.pi * f0 * 2.76 * t) * np.exp(-t * 7.0)
           + 0.10 * np.sin(2 * np.pi * f0 * 5.40 * t) * np.exp(-t * 14.0)
           + 0.04 * np.sin(2 * np.pi * f0 * 8.93 * t) * np.exp(-t * 24.0))
    att = np.clip(t / 0.002, 0.0, 1.0)
    tail = np.clip((n / SR - t) / 0.05, 0.0, 1.0)
    return sig * att * tail * 0.30 * vel


def pluck(midi, dur, vel=1.0, rng=None, bright=1.0):
    """A soft nylon pluck, between a ukulele and a small harp: decaying harmonics, highs fade first."""
    rng = rng or np.random.default_rng(0)
    f0 = midi_to_hz(midi)
    n = int(min(1.6, 0.35 + dur * 1.2) * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for k in range(1, 9):
        if f0 * k > 9000:
            break
        amp = (1.0 / k ** 1.25) * (bright if k > 2 else 1.0)
        sig += amp * np.sin(2 * np.pi * f0 * k * t * (1.0 + 0.0004 * k * k) + rng.uniform(0, 0.4)) * np.exp(-t * (2.2 + 2.1 * k))
    click = band_noise("snap", n, rng) * np.exp(-t / 0.004) * 0.15
    att = np.clip(t / 0.003, 0.0, 1.0)
    tail = np.clip((n / SR - t) / 0.04, 0.0, 1.0)
    return (sig + click) * att * tail * 0.32 * vel


def bass(midi, dur, vel=1.0, rng=None, stacc=False):
    """Round pizzicato bass: sine plus a touch of second harmonic, plucked envelope."""
    f0 = midi_to_hz(midi)
    hold = dur * (0.45 if stacc else 0.85)
    n = int((hold + 0.12) * SR)
    t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f0 * t) + 0.32 * np.sin(4 * np.pi * f0 * t) + 0.08 * np.sin(6 * np.pi * f0 * t)
    env = np.exp(-t * (3.2 if not stacc else 6.0)) * np.clip(t / 0.006, 0.0, 1.0)
    env *= np.clip((hold + 0.12 - t) / 0.12, 0.0, 1.0)
    return sig * env * 0.50 * vel


def kick(vel=1.0, rng=None):
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    f = 52.0 + 70.0 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 16.0) * np.clip(t / 0.002, 0, 1) * 0.55 * vel


def shaker(vel=1.0, rng=None):
    rng = rng or np.random.default_rng(0)
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    env = np.clip(t / 0.012, 0, 1) * np.exp(-t * 45.0)
    return band_noise("shaker", n, rng) * env * 0.16 * vel


def snap(vel=1.0, rng=None):
    rng = rng or np.random.default_rng(0)
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    body = band_noise("snap", n, rng) * np.exp(-t * 60.0)
    tone = np.sin(2 * np.pi * 1850.0 * t) * np.exp(-t * 90.0) * 0.3
    return (body + tone) * np.clip(t / 0.0008, 0, 1) * 0.22 * vel


def woodblock(vel=1.0, rng=None, high=True):
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    f = 1250.0 if high else 900.0
    sig = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 1.48 * t)
    return sig * np.exp(-t * 70.0) * np.clip(t / 0.0006, 0, 1) * 0.16 * vel


def sleigh(vel=1.0, rng=None):
    """A shake of small jingle bells: a cluster of very high inharmonic pings with a jittered start."""
    rng = rng or np.random.default_rng(0)
    n = int(0.32 * SR)
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for _ in range(9):
        f = rng.uniform(4800.0, 9200.0)
        off = int(rng.uniform(0.0, 0.035) * SR)
        tt = t[: n - off]
        sig[off:] += np.sin(2 * np.pi * f * tt + rng.uniform(0, 6.28)) * np.exp(-tt * rng.uniform(16.0, 30.0)) * rng.uniform(0.4, 1.0)
    sig += band_noise("shaker", n, rng) * np.exp(-t * 30.0) * 0.6
    return sig * 0.075 * vel


def rain(n, rng=None):
    rng = rng or np.random.default_rng(0)
    out = np.zeros(n)
    step = SR * 6 - 10
    for s in range(0, n, step):
        seg = band_noise("rain", min(step, n - s), rng)
        out[s:s + len(seg)] = seg
    slow = 0.75 + 0.25 * np.sin(2 * np.pi * np.arange(n) / SR / 7.0)
    return out * slow * 0.018


# ---------------------------------------------------------------------------------------------
# effects
# ---------------------------------------------------------------------------------------------
def _comb(x, d, g):
    y = np.copy(x)
    for s in range(d, len(y), d):
        e = min(s + d, len(y))
        y[s:e] += g * y[s - d:e - d]
    return y


def _allpass(x, d, g):
    y = np.zeros_like(x)
    xd = np.concatenate([np.zeros(d), x[:-d]]) if d < len(x) else np.zeros_like(x)
    # y[n] = -g x[n] + x[n-d] + g y[n-d]
    base = -g * x + xd
    y[:d] = base[:d]
    for s in range(d, len(y), d):
        e = min(s + d, len(y))
        y[s:e] = base[s:e] + g * y[s - d:e - d]
    return y


def reverb(x, room=0.78, seed_ms=(29.7, 37.1, 41.1, 43.7)):
    """Small, warm Schroeder room (4 combs into 2 allpasses), with a little high damping."""
    acc = np.zeros_like(x)
    for ms in seed_ms:
        acc += _comb(x, int(ms * SR / 1000.0), room)
    acc /= len(seed_ms)
    acc = _allpass(acc, int(5.0 * SR / 1000.0), 0.7)
    acc = _allpass(acc, int(1.7 * SR / 1000.0), 0.7)
    # gentle damping: a short moving average takes the fizz off the tail
    k = 6
    acc = np.convolve(acc, np.ones(k) / k, mode="same")
    return acc


def soft_clip(x, drive=1.0):
    return np.tanh(x * drive) / math.tanh(drive)

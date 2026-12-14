"""POP-05 (NetRunner 12-09): Children of the Rift's own sound set, made here from sine, noise and envelopes (no samples, no
borrowed sounds: own IP). Seeded, so a re-run makes the same files. Writes sound/<name>.wav, and sound/<name>.ogg when ffmpeg
is on the PATH (the browser build plays .ogg; the PC plays either).   python tools/make_sounds.py"""
import os
import shutil
import subprocess
import wave

import numpy as np

RATE = 22050
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'sound')
rng = np.random.default_rng(1209)


def t_of(sec):
    return np.arange(int(RATE * sec)) / RATE


def env(n, attack=0.005, release=0.2, sec=None):
    sec = sec or n / RATE
    t = np.arange(n) / RATE
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    r = np.clip((sec - t) / max(release, 1e-4), 0, 1)
    return a * r


def sweep(f0, f1, sec, shape='sine'):
    t = t_of(sec)
    f = np.geomspace(f0, f1, len(t))
    ph = 2 * np.pi * np.cumsum(f) / RATE
    if shape == 'saw':
        return 2 * ((ph / (2 * np.pi)) % 1.0) - 1
    return np.sin(ph)


def tone(f, sec, harm=(1.0,)):
    t = t_of(sec)
    return sum(a * np.sin(2 * np.pi * f * (i + 1) * t) for i, a in enumerate(harm))


def noise(sec):
    return rng.uniform(-1, 1, int(RATE * sec))


def lowpass(x, k=0.15):
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += k * (v - acc)
        y[i] = acc
    return y


def pad(*parts):
    n = max(len(p) for p in parts)
    return sum(np.pad(p, (0, n - len(p))) for p in parts)


def at(x, sec, total):
    out = np.zeros(int(RATE * total))
    i = int(RATE * sec)
    out[i:i + len(x)] += x[:len(out) - i]
    return out


SOUNDS = {}


def sound(fn):
    SOUNDS[fn.__name__] = fn
    return fn


@sound
def die():            # the die: plastic ticks on a table, slowing
    total = 0.7
    out = np.zeros(int(RATE * total))
    t, gap = 0.0, 0.03
    while t < 0.6:
        click = noise(0.012) * env(int(RATE * 0.012), 0.001, 0.01) * 0.6 + tone(rng.uniform(1800, 2600), 0.012) * env(int(RATE * 0.012), 0.001, 0.01) * 0.4
        out += at(click, t, total)
        t += gap
        gap *= 1.18
    return out


@sound
def nat20():          # a natural 20: a bright rising chime, three notes
    total = 0.9
    notes = [(880, 0.0), (1108.7, 0.09), (1318.5, 0.18), (1760, 0.27)]
    return sum(at(tone(f, 0.6, (1, 0.4, 0.15)) * env(int(RATE * 0.6), 0.004, 0.5), s, total) for f, s in notes) * 0.5


@sound
def nat1():           # a natural 1: a sour falling buzz
    x = sweep(330, 110, 0.6, 'saw') * 0.5 + sweep(338, 113, 0.6, 'saw') * 0.5
    return lowpass(x, 0.25) * env(len(x), 0.005, 0.35)


@sound
def hit():            # a hit on a foe: a sharp crack and a low thump
    crack = lowpass(noise(0.08), 0.6) * env(int(RATE * 0.08), 0.001, 0.07)
    thump = sweep(160, 50, 0.18) * env(int(RATE * 0.18), 0.002, 0.15)
    return pad(crack * 0.7, thump * 0.9)


@sound
def hurt():           # the crew is hit: duller, closer, a grunt of static
    body = lowpass(noise(0.2), 0.08) * env(int(RATE * 0.2), 0.002, 0.18)
    low = sweep(110, 60, 0.25) * env(int(RATE * 0.25), 0.002, 0.2)
    return pad(body * 0.9, low * 0.8)


@sound
def down():           # someone goes down: a long low fall
    x = sweep(220, 40, 1.0) * env(int(RATE * 1.0), 0.01, 0.8)
    return x + lowpass(noise(1.0), 0.03) * env(int(RATE * 1.0), 0.01, 0.9) * 0.4


@sound
def dive():           # into the net: a falling whoosh into a cold tone
    whoosh = lowpass(noise(0.9), 0.12) * env(int(RATE * 0.9), 0.3, 0.4) * np.linspace(1, 0.3, int(RATE * 0.9))
    fall = sweep(1200, 200, 0.9) * env(int(RATE * 0.9), 0.05, 0.3) * 0.35
    cold = at(tone(196, 0.6, (1, 0.5, 0.25)) * env(int(RATE * 0.6), 0.05, 0.5) * 0.5, 0.7, 1.4)
    return pad(whoosh, fall, cold)


@sound
def surface():        # out of the net: the dive played upward, shorter
    return np.concatenate([sweep(200, 900, 0.5) * env(int(RATE * 0.5), 0.05, 0.2) * 0.5, np.zeros(int(RATE * 0.1))])


@sound
def breach():         # the Breach: a low hum that swells, with a green shimmer on top
    t = t_of(1.2)
    hum = np.sin(2 * np.pi * 55 * t) * 0.6 + np.sin(2 * np.pi * 110.5 * t) * 0.3
    shimmer = np.sin(2 * np.pi * (1320 + 40 * np.sin(2 * np.pi * 7 * t)) * t) * 0.12
    return (hum + shimmer) * env(len(t), 0.4, 0.6)


@sound
def node():           # a pull at the node: a quick electric zap up
    x = sweep(300, 2400, 0.22, 'saw') * env(int(RATE * 0.22), 0.002, 0.12)
    return lowpass(x, 0.4) * 0.8


@sound
def click():          # a choice made: one soft tick
    return tone(1500, 0.03) * env(int(RATE * 0.03), 0.001, 0.025) * 0.4


def write(name, x):
    x = x / max(1e-6, np.max(np.abs(x))) * 0.8
    pcm = (x * 32767).astype('<i2')
    path = os.path.join(OUT, name + '.wav')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    ff = shutil.which('ffmpeg')
    if ff:
        subprocess.run([ff, '-y', '-loglevel', 'error', '-i', path, '-c:a', 'libvorbis', '-q:a', '4', os.path.join(OUT, name + '.ogg')], check=True)
    return path


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for name, fn in SOUNDS.items():
        write(name, fn())
        print(name)

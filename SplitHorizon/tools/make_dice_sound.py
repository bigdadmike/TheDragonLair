"""make_dice_sound.py - the dice tray's two sounds for Split Horizon (Doc, SH2-20; owner 2026-12-02 00:30: "Split Horizon 2
and Starfall need this too", the dice and retro sound Ashfall got that night). The same old-console sound chip as
Ashfall's tools/make_chiptune.py (two pulse waves, a triangle, a noise channel), our own synthesis, standard library only:

  dice  a d20 rattling across the desk and stopping (the tray plays it when the dice land)
  crit  a natural 20: a sparkle that climbs

It writes only these two files into data/sound and touches no other sound (tools/make_sound.py makes the rest).

    python tools/make_dice_sound.py
"""
import math
import os
import random
import struct
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'data', 'sound')
RATE = 22050
NOTES = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9,
         'A#': 10, 'Bb': 10, 'B': 11}


def hz(note):
    """'A4' -> 440.0; a number is a MIDI note."""
    if isinstance(note, (int, float)):
        return 440.0 * 2 ** ((note - 69) / 12.0)
    name, octave = note[:-1], int(note[-1])
    return 440.0 * 2 ** ((NOTES[name] + 12 * (octave + 1) - 69) / 12.0)


def midi(note):
    name, octave = note[:-1], int(note[-1])
    return NOTES[name] + 12 * (octave + 1)


# ---------------------------------------------------------------- the sound chip
def pulse(f, n, duty=0.5, vol=0.3, slide=0.0, vib=0.0):
    out, ph = [], 0.0
    for i in range(n):
        t = i / RATE
        ff = f * (1 + slide * t) * (1 + vib * math.sin(2 * math.pi * 5.5 * t))
        ph = (ph + ff / RATE) % 1.0
        out.append(vol if ph < duty else -vol)
    return out


def tri(f, n, vol=0.4, slide=0.0):
    out, ph = [], 0.0
    for i in range(n):
        ff = f * (1 + slide * i / RATE)
        ph = (ph + ff / RATE) % 1.0
        v = 4 * ph - 1 if ph < 0.5 else 3 - 4 * ph
        out.append(round(v * 7) / 7 * vol)                   # a stepped triangle, like the chip's
    return out


def nse(n, vol=0.3, period=1, seed=1):
    """Noise: a 15-bit shift register, held for `period` samples (low period = hiss, high = crunch)."""
    reg, out, v = 1 + seed % 32767, [], 0.0
    for i in range(n):
        if i % max(1, period) == 0:
            bit = (reg ^ (reg >> 1)) & 1
            reg = (reg >> 1) | (bit << 14)
            v = vol if reg & 1 else -vol
        out.append(v)
    return out


def adsr(s, a=0.005, d=0.06, sus=0.6, r=0.05):
    n = len(s)
    A, D, R = int(a * RATE), int(d * RATE), int(r * RATE)
    for i in range(n):
        if i < A:
            g = i / max(1, A)
        elif i < A + D:
            g = 1 - (1 - sus) * (i - A) / max(1, D)
        else:
            g = sus
        if i > n - R:
            g *= max(0.0, (n - i) / max(1, R))
        s[i] *= g
    return s


def drop(s, tau):
    return [v * math.exp(-i / (tau * RATE)) for i, v in enumerate(s)]


def put(dst, src, at, gain=1.0):
    for k, v in enumerate(src):
        j = at + k
        if j >= len(dst):
            break
        dst[j] += v * gain


def write(name, s, peak=0.85):
    os.makedirs(OUT, exist_ok=True)
    top = max(1e-9, max(abs(v) for v in s))
    scale = peak / top
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, v * scale)) * 32767)) for v in s))
    return name


def secs(t):
    return int(t * RATE)


# ---------------------------------------------------------------- the two sounds
def seq(notes, step, duty=0.25, vol=0.3, voice='pulse', hold=0.9):
    out = []
    for nt in notes:
        n = secs(step)
        if nt is None:
            out += [0.0] * n
            continue
        body = pulse(hz(nt), int(n * hold), duty, vol) if voice == 'pulse' else tri(hz(nt), int(n * hold), vol)
        out += adsr(body, 0.003, 0.04, 0.55, 0.02) + [0.0] * (n - int(n * hold))
    return out


def fx_dice():                     # a d20 rattling across the table, then stopping
    s = [0.0] * secs(0.5)
    r = random.Random(4)
    t = 0.0
    for k in range(7):
        put(s, drop(nse(secs(0.03), 0.4, r.choice((2, 3, 4)), k + 1), 0.008), secs(t))
        put(s, drop(pulse(1200 + r.randint(-200, 300), secs(0.02), 0.5, 0.12), 0.006), secs(t))
        t += 0.03 + 0.012 * k
    return write('dice', s)


def fx_crit():                     # a natural 20: a sparkle that climbs
    s = seq(['G5', 'C6', 'E6', 'G6', 'C7'], 0.04, 0.125, 0.22)
    s += drop(pulse(hz('C7'), secs(0.4), 0.125, 0.2, vib=0.02), 0.12)
    return write('crit', s)


if __name__ == '__main__':
    print(fx_dice(), fx_crit())

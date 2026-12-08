"""make_floor_music.py - the floor's music for Split Horizon 2 (Doc, SH2-24; owner 2026-12-01 23:30 for Ashfall, "Is there better
sound we could use? Want the retro feel", and 00:48 "They both need the full treatment"). The same old-console sound chip
as Ashfall's tools/make_chiptune.py, our own synthesis (a seeded walk over our own progression), standard library only:

  fight  the music under a floor fight (the door's guards, the stairwell, the way out): a driving minor loop with drums
  floor  the plain ambience there when Settings > Music is off: a low hum of the building and the street outside

It writes only these two files into data/sound and touches no other sound.

    python tools/make_floor_music.py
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


# ---------------------------------------------------------------- the music
CHORDS = {'Am': ['A', 'C', 'E'], 'F': ['F', 'A', 'C'], 'C': ['C', 'E', 'G'], 'G': ['G', 'B', 'D'], 'Dm': ['D', 'F', 'A'],
          'Em': ['E', 'G', 'B'], 'D': ['D', 'F#', 'A'], 'E': ['E', 'G#', 'B'], 'Bb': ['Bb', 'D', 'F'], 'Cm': ['C', 'Eb', 'G'],
          'Ab': ['Ab', 'C', 'Eb'], 'Eb': ['Eb', 'G', 'Bb'], 'Fm': ['F', 'Ab', 'C'], 'Gm': ['G', 'Bb', 'D'], 'Bdim': ['B', 'D', 'F']}


def tones(chord, octave):
    return [midi(n + str(octave)) for n in CHORDS[chord]]


SCALES = {'Am': [9, 11, 0, 2, 4, 5, 7], 'Dm': [2, 4, 5, 7, 9, 10, 0], 'Em': [4, 6, 7, 9, 11, 0, 2], 'Cm': [0, 2, 3, 5, 7, 8, 10]}
RHYTHMS = [[1, 0, 1, 1, 0, 1, 0, 0], [1, 0, 0, 1, 1, 0, 1, 0], [1, 1, 0, 1, 0, 0, 1, 0], [1, 0, 1, 0, 1, 0, 1, 1], [1, 0, 0, 0, 1, 0, 1, 0]]


def scale_step(note, n, pcs):
    """Move n steps along the scale (pcs: pitch classes) from note."""
    cur = note
    for _ in range(abs(n)):
        d = 1 if n > 0 else -1
        cur += d
        while cur % 12 not in pcs:
            cur += d
    return cur


def motif(rng, length, chord_seq, octave, rest_p=0.25, key='Am'):
    """A melody, one entry per eighth note (MIDI or None). Two bar-rhythms alternate; strong beats land on chord tones;
    the notes between move by step in the key; it stays within an octave and a half, and ends on the home note."""
    pcs = SCALES.get(key, SCALES['Am'])
    bars = length // 8
    r1, r2 = rng.choice(RHYTHMS), rng.choice(RHYTHMS)
    contour = [rng.choice((-2, -1, -1, 1, 1, 2)) for _ in range(8)]
    lo = midi(key.rstrip('m') + str(octave)) - 3
    hi = lo + 15
    cur = midi(key.rstrip('m') + str(octave))
    out = []
    for b in range(bars):
        ch = chord_seq[b % len(chord_seq)]
        rhythm = list(r1 if b % 2 == 0 else r2)
        if rng.random() < rest_p:                         # a little variation, so a repeat is not a copy
            k = rng.randrange(1, 8)
            rhythm[k] = 1 - rhythm[k]
        for k in range(8):
            if not rhythm[k]:
                out.append(None)
                continue
            if k in (0, 4):
                cands = [m for o in (octave - 1, octave, octave + 1) for m in tones(ch, o) if lo <= m <= hi]
                cur = min(cands, key=lambda m: abs(m - cur) + rng.random() * 2)
            else:
                nxt = scale_step(cur, contour[k], pcs)
                if not lo <= nxt <= hi:
                    nxt = scale_step(cur, -contour[k], pcs)
                cur = nxt
            out.append(cur)
    home = midi(key.rstrip('m') + str(octave))
    if out:
        out[-8:] = [home, None, None, None, None, None, None, None]
    return out


def render(total, bars, progression, seed, lead_duty=0.25, lead_vol=0.13, arp=True, arp_vol=0.06, bass_vol=0.22, drums=False,
           octave=5, sparse=0.25, swing=0.0, pad=False, key='Am'):
    """One loop exactly `total` samples long: `bars` bars of 8 eighth notes over `progression` (one chord a bar)."""
    rng = random.Random(seed)
    step = total // (bars * 8)
    s = [0.0] * total
    half = bars // 2
    theme = motif(rng, half * 8, progression[:half], octave, sparse, key)
    answer = motif(rng, (bars - half) * 8, progression[half:bars], octave, sparse, key)
    answer[:16] = theme[:16]                               # the answer starts like the theme: it sounds like one tune
    melody = theme + answer
    for i, m in enumerate(melody):
        if m is None:
            continue
        held = 1
        while i + held < len(melody) and melody[i + held] is None and held < 4:
            held += 1
        n = step * held
        at = i * step + (int(step * swing) if i % 2 else 0)
        put(s, adsr(pulse(hz(m), n, lead_duty, lead_vol, vib=0.006 if held > 1 else 0.0), 0.004, 0.05, 0.6, 0.03), at)
    for b in range(bars):
        ch = progression[b % len(progression)]
        root = tones(ch, 2)[0]
        bar0 = b * 8 * step
        for k in (0, 4) if not drums else range(0, 8, 2):   # the bass: half notes, or driving quarters in a fight
            note = root if (k // 2) % 2 == 0 or not drums else root + 7
            put(s, adsr(tri(hz(note), step * (4 if not drums else 2) - 50, bass_vol), 0.004, 0.08, 0.8, 0.02), bar0 + k * step)
        if arp:                                             # a soft arpeggio, sixteenths, on the second pulse channel
            ts = tones(ch, 4)
            for k in range(16):
                put(s, adsr(pulse(hz(ts[k % 3] + (12 if k % 6 == 5 else 0)), step // 2 - 20, 0.125, arp_vol), 0.002, 0.03, 0.4, 0.01),
                    bar0 + k * (step // 2))
        if pad:
            ts = tones(ch, 3)
            for t in ts:
                put(s, adsr(pulse(hz(t), 8 * step - 100, 0.5, 0.025), 0.3, 0.5, 0.7, 0.4), bar0)
        if drums:
            for k in range(8):
                if k in (0, 4) or (k == 6 and b % 2):
                    put(s, drop(tri(110, step, 0.5, slide=-2.5), 0.05), bar0 + k * step)            # kick
                if k in (2, 6):
                    put(s, drop(nse(step, 0.22, 2, b * 8 + k), 0.04), bar0 + k * step)              # snare
                put(s, drop(nse(step // 3, 0.06, 1, k), 0.01), bar0 + k * step)                    # hat
    for i in range(min(400, total)):                       # no click at the seam
        g = i / 400.0
        s[i] *= g
        s[-1 - i] *= g
    return s




def floor_hum():
    """A building at night: the mains hum, a fan, the street through a wall. Six seconds, loops clean."""
    n = secs(6.0)
    s = [0.0] * n
    put(s, tri(55, n, 0.18), 0)
    put(s, tri(110, n, 0.05), 0)
    hiss = nse(n, 0.03, 6, 7)
    put(s, hiss, 0)
    for i in range(min(400, n)):
        g = i / 400.0
        s[i] *= g
        s[-1 - i] *= g
    return write('floor', s, 0.5)


if __name__ == '__main__':
    print(write('fight', render(secs(19.2), 16, ['Em', 'Em', 'C', 'D', 'Em', 'Em', 'C', 'Bdim'] * 2, 52, key='Em', lead_duty=0.125,
                              lead_vol=0.12, arp_vol=0.05, bass_vol=0.3, drums=True, octave=5, sparse=0.2), 0.8), floor_hum())

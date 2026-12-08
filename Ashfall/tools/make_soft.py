"""make_soft.py - Ashfall's sound, second pass (Doc 1.9.48; owner 2026-12-02 09:04-09:06: "cleaner ambience... in the
background, not competing with the reader or any other effect. Music is... a little jarring, can we smooth it out...
and effects... so things are not jarring"). Our own synthesis and our own tunes, standard library only.

  - Music: the same tunes as make_chiptune.py (the same seeded melodies and progressions), played by soft voices instead
    of the sound chip's square waves: a breathy flute-like lead, a marimba-like arpeggio, a round bass, slow pads, brushed
    drums for fights; then a gentle low-pass and a small room. Quiet on purpose: it sits under the reader.
  - Ambience: the wind, rain, town and deep-place loops, low-passed (no hiss), evened out and set well under the music.
  - Effects: the same names, remade round and short, a little room on them, never louder than the reader.

Levels (RMS, 0-1): effects about 0.12, music about 0.07, ambience about 0.05. The game's volume settings scale from there.

    python tools/make_soft.py
"""
import math
import os
import random
import struct
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_chiptune as chip                                 # noqa: E402  (the tunes: motif, tones, hz, the progressions)

RATE = chip.RATE
OUT = chip.OUT
secs = chip.secs
hz = chip.hz


# ---------------------------------------------------------------- soft voices
def voice(f, n, harm=(1.0, 0.15, 0.05), vol=0.3, vib=0.0, slide=0.0, breath=0.0, seed=1):
    """A tone from a few sine harmonics (no hard edges), with a little vibrato after the attack and an optional breath."""
    out, ph = [0.0] * n, 0.0
    r = random.Random(seed)
    lp = 0.0
    for i in range(n):
        t = i / RATE
        ff = f * (1 + slide * t) * (1 + vib * min(1.0, t * 4) * math.sin(2 * math.pi * 5.0 * t))
        ph += 2 * math.pi * ff / RATE
        v = sum(a * math.sin(ph * (k + 1)) for k, a in enumerate(harm))
        if breath:
            lp += 0.08 * (r.uniform(-1, 1) - lp)
            v += breath * lp
        out[i] = v * vol
    return out


def env(s, a=0.02, d=0.1, sus=0.7, r=0.08):
    n = len(s)
    A, D, R = max(1, int(a * RATE)), max(1, int(d * RATE)), max(1, int(r * RATE))
    for i in range(n):
        if i < A:
            g = (1 - math.cos(math.pi * i / A)) / 2              # a soft (raised-cosine) attack: no click
        elif i < A + D:
            g = 1 - (1 - sus) * (i - A) / D
        else:
            g = sus
        if i > n - R:
            g *= (1 + math.cos(math.pi * (i - (n - R)) / R)) / 2
        s[i] *= g
    return s


def pluck(f, n, vol=0.2, tau=0.25, harm=(1.0, 0.3, 0.1, 0.05)):
    """A marimba or soft bell: sines that fade, the higher ones faster."""
    out = [0.0] * n
    for k, a in enumerate(harm):
        w = 2 * math.pi * f * (k + 1) / RATE
        t2 = tau / (1 + k * 1.5)
        for i in range(n):
            out[i] += vol * a * math.sin(w * i) * math.exp(-i / (t2 * RATE))
    a_n = int(0.003 * RATE)
    for i in range(min(a_n, n)):
        out[i] *= i / a_n
    return out


def noise(n, vol=0.2, seed=1, smooth=0.5):
    r = random.Random(seed)
    out, lp = [0.0] * n, 0.0
    for i in range(n):
        lp += (1 - smooth) * (r.uniform(-1, 1) - lp)
        out[i] = lp * vol
    return out


def lowpass(s, cutoff, loop=False):
    """A two-pole low-pass (two one-poles). loop=True warms up on the tail, so a loop stays seamless."""
    a = 1 - math.exp(-2 * math.pi * cutoff / RATE)
    for _ in range(2):
        y = 0.0
        if loop:
            for v in s[-4000:]:
                y += a * (v - y)
        for i, v in enumerate(s):
            y += a * (v - y)
            s[i] = y
    return s


def room(s, mix=0.18, loop=False, size=1.0):
    """A small room: four feedback combs into an all-pass (Schroeder). loop=True wraps the tail to the start."""
    n = len(s)
    out = [0.0] * n
    for d_ms, fb in ((29.7, 0.72), (37.1, 0.70), (41.1, 0.68), (43.7, 0.66)):
        d = int(d_ms * size * RATE / 1000)
        buf = [0.0] * d
        k = 0
        passes = 2 if loop else 1
        for p in range(passes):
            for i in range(n):
                y = buf[k]
                buf[k] = s[i] + y * fb
                k = (k + 1) % d
                if p == passes - 1:
                    out[i] += y * 0.25
    d = int(5.0 * RATE / 1000)
    buf, k, g = [0.0] * d, 0, 0.5
    for i in range(n):
        x = out[i]
        y = buf[k]
        buf[k] = x + y * g
        out[i] = y - g * x
        k = (k + 1) % d
    return [a * (1 - mix) + b * mix for a, b in zip(s, out)]


def put(dst, src, at, gain=1.0):
    for k, v in enumerate(src):
        j = at + k
        if j >= len(dst):
            break
        dst[j] += v * gain


def level(s, rms, peak=0.8):
    """Set the loudness by RMS (what the ear hears), never past peak."""
    r = math.sqrt(sum(v * v for v in s[::3]) / max(1, len(s[::3])))
    top = max(1e-9, max(abs(v) for v in s))
    g = min(rms / max(1e-9, r), peak / top)
    return [v * g for v in s]


def write(name, s):
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1.0, min(1.0, v)) * 32767)) for v in s))
    return name


def read(name):
    import array
    with wave.open(os.path.join(OUT, name + '.wav'), 'rb') as w:
        return [v / 32767.0 for v in array.array('h', w.readframes(w.getnframes()))]


def edges(s, n=600):
    for i in range(min(n, len(s))):
        g = (1 - math.cos(math.pi * i / n)) / 2
        s[i] *= g
        s[-1 - i] *= g
    return s


# ---------------------------------------------------------------- music: the same tunes, soft voices
LEAD = (1.0, 0.22, 0.08, 0.03)            # flute-ish
BASS = (1.0, 0.25, 0.05)


def render(total, bars, progression, seed, octave=5, sparse=0.25, key='Am', drums=False, arp=True, pad=False, lead_vol=0.16):
    rng = random.Random(seed)
    step = total // (bars * 8)
    s = [0.0] * total
    half = bars // 2
    theme = chip.motif(rng, half * 8, progression[:half], octave, sparse, key)
    answer = chip.motif(rng, (bars - half) * 8, progression[half:bars], octave, sparse, key)
    answer[:16] = theme[:16]
    melody = theme + answer
    for i, m in enumerate(melody):
        if m is None:
            continue
        held = 1
        while i + held < len(melody) and melody[i + held] is None and held < 4:
            held += 1
        n = step * held + step // 2                          # a little legato: each note runs into the next
        put(s, env(voice(hz(m - 12 if octave >= 5 else m), n, LEAD, lead_vol, vib=0.004, breath=0.05, seed=i), 0.035, 0.12, 0.75, 0.12), i * step)
    for b in range(bars):
        ch = progression[b % len(progression)]
        root = chip.tones(ch, 2)[0]
        bar0 = b * 8 * step
        for k in ((0, 4) if not drums else range(0, 8, 2)):
            note = root if (k // 2) % 2 == 0 or not drums else root + 7
            put(s, env(voice(hz(note), step * (4 if not drums else 2), BASS, 0.22), 0.02, 0.15, 0.7, 0.08), bar0 + k * step)
        if arp:
            ts = chip.tones(ch, 4)
            for k in range(8):                               # eighths now, not sixteenths: calmer
                put(s, pluck(hz(ts[k % 3]), step * 2, 0.045, 0.22), bar0 + k * step)
        if pad or not drums:
            for t in chip.tones(ch, 3):
                put(s, env(voice(hz(t), 8 * step + step, (1.0, 0.08), 0.03 if pad else 0.018, vib=0.002), 0.5, 0.6, 0.8, 0.6), bar0)
        if drums:
            for k in range(8):
                if k in (0, 4) or (k == 6 and b % 2):
                    put(s, [v * math.exp(-i / (0.09 * RATE)) for i, v in enumerate(voice(70, step, (1.0, 0.1), 0.5, slide=-0.8))], bar0 + k * step)
                if k in (2, 6):
                    put(s, [v * math.exp(-i / (0.06 * RATE)) for i, v in enumerate(noise(step, 0.18, b * 8 + k, 0.55))], bar0 + k * step)
    s = lowpass(s, 2600, loop=True)
    s = room(s, 0.22, loop=True)
    return edges(s)


def amb_len(name):
    with wave.open(os.path.join(OUT, name + '.wav'), 'rb') as w:
        return w.getnframes()


def music():
    made = []
    made.append(write('m_town', level(render(amb_len('town'), 16, ['Am', 'F', 'C', 'G', 'Am', 'F', 'G', 'E'] * 2, 31, octave=5, sparse=0.3), 0.07)))
    made.append(write('m_wind', level(render(amb_len('wind'), 12, ['Dm', 'C', 'Dm', 'Am', 'Bb', 'C'] * 2, 32, key='Dm', arp=False, octave=5, sparse=0.45, pad=True), 0.065)))
    made.append(write('m_rain', level(render(amb_len('rain'), 10, ['Em', 'C', 'G', 'D', 'Em'] * 2, 33, key='Em', octave=5, sparse=0.4), 0.065)))
    made.append(write('m_drone', level(render(amb_len('drone') * 6, 8, ['Am', 'Bdim', 'Am', 'E', 'Fm', 'E', 'Am', 'E'], 34, arp=False, octave=4, sparse=0.6, pad=True), 0.06)))
    made.append(write('m_battle', level(render(secs(25.6), 16, ['Cm', 'Cm', 'Ab', 'Bb', 'Cm', 'Cm', 'Ab', 'G'] * 2, 35, key='Cm', drums=True, octave=5, sparse=0.15, lead_vol=0.18), 0.085)))
    return made


# ---------------------------------------------------------------- ambience: the same places, cleaner and further back
def ambience():
    made = []
    for name, cut, rms in (('wind', 900, 0.05), ('rain', 2200, 0.05), ('town', 1800, 0.045), ('drone', 700, 0.05)):
        src = os.path.join(OUT, 'chip', name + '.wav')       # the first set, kept in sound\chip (Settings: Sound style)
        import array
        with wave.open(src, 'rb') as w:
            s = [v / 32767.0 for v in array.array('h', w.readframes(w.getnframes()))]
        s = lowpass(s, cut, loop=True)
        made.append(write(name, level(s, rms, 0.5)))
    return made


# ---------------------------------------------------------------- effects: round, short, under the reader
def fx(name, s, rms=0.11, peak=0.6, wet=0.15):
    s = lowpass(s, 3500)
    s = s + [0.0] * secs(0.25)                               # room for the tail
    s = room(s, wet)
    s = edges(s, 200)
    return write(name, level(s, rms, peak))


def notes(seq, step, vol=0.2, tau=0.3):
    out = [0.0] * (secs(step) * len(seq) + secs(0.6))
    for k, nt in enumerate(seq):
        if nt:
            put(out, pluck(hz(nt), secs(0.6), vol, tau), secs(step) * k)
    return out


def effects():
    made = []
    s = notes(['A3', 'C4', 'E4', 'A4'], 0.08, 0.22, 0.35)                                   # a fight starts: a rising call
    put(s, env(voice(hz('A3'), secs(0.5), (1.0, 0.3, 0.1), 0.12), 0.05, 0.1, 0.7, 0.3), secs(0.32))
    made.append(fx('alarm', s, 0.12))
    s = [0.0] * secs(0.55)                                                                  # dice: wooden ticks, slowing
    r, t = random.Random(4), 0.0
    for k in range(7):
        put(s, pluck(900 + r.randint(-150, 250), secs(0.05), 0.25, 0.012, (1.0, 0.4)), secs(t))
        t += 0.03 + 0.012 * k
    made.append(fx('dice', s, 0.09))
    s = [v * math.exp(-i / (0.05 * RATE)) for i, v in enumerate(noise(secs(0.2), 0.5, 3, 0.7))]   # a hit: a dull knock
    put(s, [v * math.exp(-i / (0.07 * RATE)) for i, v in enumerate(voice(140, secs(0.2), (1.0, 0.2), 0.5, slide=-1.5))], 0)
    made.append(fx('hit', s, 0.12))
    made.append(fx('thud', [v * math.exp(-i / (0.09 * RATE)) for i, v in enumerate(voice(65, secs(0.25), (1.0, 0.15), 0.6, slide=-0.8))], 0.12))
    made.append(fx('miss', env(noise(secs(0.22), 0.4, 6, 0.85), 0.06, 0.05, 0.6, 0.12), 0.06))      # a soft swish
    made.append(fx('fail', notes(['E4', 'C4', 'A3'], 0.12, 0.2, 0.3), 0.1))
    made.append(fx('win', notes(['C4', 'E4', 'G4', 'C5', None, 'G4', 'C5'], 0.1, 0.2, 0.45), 0.11))
    made.append(fx('down', env(voice(hz('C4'), secs(0.9), (1.0, 0.2, 0.05), 0.25, slide=-0.5), 0.02, 0.1, 0.7, 0.5), 0.1))
    made.append(fx('level', notes(['C4', 'E4', 'G4', 'C5', 'E5', 'G5'], 0.07, 0.18, 0.5), 0.11))
    made.append(fx('quest', notes(['G4', 'D5', 'G5'], 0.1, 0.2, 0.6), 0.1))
    made.append(fx('crit', notes(['G5', 'C6', 'E6', 'G6'], 0.05, 0.16, 0.4), 0.09))
    made.append(fx('trade', notes(['B5', 'E6'], 0.08, 0.18, 0.3), 0.09))
    made.append(fx('rest', notes(['E4', None, 'G4', 'A4', None, 'G4', 'E4', None, 'D4', 'E4'], 0.18, 0.16, 0.8), 0.08, wet=0.25))
    made.append(fx('lit', notes(['A5', 'E6'], 0.09, 0.18, 0.25), 0.09))
    return made


if __name__ == '__main__':
    import time
    t = time.time()
    a = ambience()
    m = music()
    e = effects()
    print('made %d ambience, %d music, %d effects in %.0fs (%s)' % (len(a), len(m), len(e), time.time() - t, os.path.normpath(OUT)))

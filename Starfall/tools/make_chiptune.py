"""make_chiptune.py - Starfall's retro sound (Doc SF-4, from Ashfall 1.9.26; owner 2026-12-01 23:30: "Is there better sound we could use? Want
the retro feel but sounds make a game"). Our own synthesis, standard library only, in the voice of an old console sound
chip: two pulse waves, a triangle and a noise channel.

  - Effects (replace the old ones; same names, so the game needs no change to play them): alarm (a fight starts), dice,
    hit, thud, miss, fail, win, down, level, quest; and new ones: crit (a natural 20), trade (buy or sell), rest (camp),
    lit (a LIT lamp on a device).
  - Music: one short loop for each kind of place (m_town, m_wind, m_rain, m_drone), each exactly as long as that place's
    ambience so the two can be mixed into one seamless loop by the game, and m_battle for fights.

Every melody here is written for Ashfall: chord tones picked by a seeded walk over our own progressions, so it is the
same every time this runs.

    python tools/make_chiptune.py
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


# ---------------------------------------------------------------- effects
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


def fx_alarm():                    # a fight starts: a rising two-voice fanfare sting
    a = seq(['A3', 'C4', 'E4', 'A4', 'A4'], 0.07, 0.25, 0.3)
    b = seq(['E3', 'A3', 'C4', 'E4', 'E4'], 0.07, 0.5, 0.18)
    s = [x + y for x, y in zip(a, b)]
    s += adsr(pulse(hz('A4'), secs(0.35), 0.25, 0.3, vib=0.01), 0.003, 0.1, 0.5, 0.15)
    put(s, drop(nse(secs(0.3), 0.25, 3, 7), 0.08), 0)
    return write('alarm', s)


def fx_dice():                     # a d20 rattling across the table, then stopping
    s = [0.0] * secs(0.5)
    r = random.Random(4)
    t = 0.0
    for k in range(7):
        put(s, drop(nse(secs(0.03), 0.4, r.choice((2, 3, 4)), k + 1), 0.008), secs(t))
        put(s, drop(pulse(1200 + r.randint(-200, 300), secs(0.02), 0.5, 0.12), 0.006), secs(t))
        t += 0.03 + 0.012 * k
    return write('dice', s)


def fx_hit():                      # a crunch and a falling blip
    s = drop(nse(secs(0.18), 0.5, 6, 3), 0.05)
    put(s, drop(pulse(hz('E4'), secs(0.15), 0.5, 0.3, slide=-3.0), 0.06), 0)
    return write('hit', s)


def fx_thud():
    s = drop(tri(hz('E2'), secs(0.22), 0.6, slide=-1.5), 0.08)
    put(s, drop(nse(secs(0.08), 0.3, 12, 5), 0.03), 0)
    return write('thud', s)


def fx_miss():                     # a swish past the ear
    s = adsr(nse(secs(0.2), 0.3, 1, 9), 0.05, 0.05, 0.6, 0.12)
    put(s, adsr(pulse(hz('G5'), secs(0.12), 0.125, 0.08, slide=-4.0), 0.01, 0.03, 0.5, 0.05), secs(0.03))
    return write('miss', s)


def fx_fail():                     # two notes down
    return write('fail', seq(['E4', 'C4', None], 0.11, 0.5, 0.3) + adsr(pulse(hz('A3'), secs(0.22), 0.5, 0.25), 0.003, 0.08, 0.4, 0.12))


def fx_win():                      # the fight is won: a little victory phrase
    lead = seq(['C5', 'C5', 'C5', 'C5', 'Ab4', 'Bb4', 'C5', None, 'Bb4', 'C5'], 0.1, 0.25, 0.3)
    bass = seq(['C3', None, 'C3', None, 'Ab2', None, 'Bb2', None, 'Bb2', 'C3'], 0.1, voice='tri', vol=0.4)
    s = [a + b for a, b in zip(lead, bass)]
    s += adsr([x + y for x, y in zip(pulse(hz('C5'), secs(0.6), 0.25, 0.28, vib=0.008), tri(hz('C3'), secs(0.6), 0.4))], 0.003, 0.2, 0.5, 0.3)
    return write('win', s)


def fx_down():                     # someone goes down: a long fall
    s = adsr(pulse(hz('C5'), secs(0.9), 0.5, 0.3, slide=-1.0), 0.003, 0.1, 0.7, 0.4)
    put(s, drop(nse(secs(0.4), 0.2, 20, 11), 0.15), secs(0.5))
    return write('down', s)


def fx_level():                    # level up: a climbing arpeggio and a held chord
    s = seq(['C4', 'E4', 'G4', 'C5', 'E5', 'G5', 'C6'], 0.06, 0.25, 0.28)
    held = [a + b + c for a, b, c in zip(pulse(hz('C5'), secs(0.6), 0.25, 0.2, vib=0.01), pulse(hz('E5'), secs(0.6), 0.5, 0.12),
                                         tri(hz('C3'), secs(0.6), 0.4))]
    return write('level', s + adsr(held, 0.003, 0.2, 0.6, 0.3))


def fx_quest():                    # a new quest, or one done: a bright chime
    s = seq(['G4', 'D5', 'G5'], 0.08, 0.125, 0.25)
    s += adsr([a + b for a, b in zip(pulse(hz('B5'), secs(0.5), 0.125, 0.2, vib=0.01), pulse(hz('G5'), secs(0.5), 0.5, 0.1))], 0.003, 0.15, 0.4, 0.3)
    return write('quest', s)


def fx_crit():                     # a natural 20: a sparkle that climbs
    s = seq(['G5', 'C6', 'E6', 'G6', 'C7'], 0.04, 0.125, 0.22)
    s += drop(pulse(hz('C7'), secs(0.4), 0.125, 0.2, vib=0.02), 0.12)
    return write('crit', s)


def fx_trade():                    # buying or selling: a two-note till
    return write('trade', seq(['B5', 'E6'], 0.06, 0.5, 0.25) + drop(pulse(hz('E6'), secs(0.25), 0.5, 0.2), 0.08))


def fx_rest():                     # making camp: a slow, warm phrase over a soft bass
    lead = seq(['E4', None, 'G4', 'A4', None, 'G4', 'E4', None, 'D4', 'E4', None, None], 0.16, 0.5, 0.18, hold=0.95)
    bass = seq(['A2', None, None, None, 'F2', None, None, None, 'C3', None, 'E2', None], 0.16, voice='tri', vol=0.35, hold=0.98)
    s = [a + b for a, b in zip(lead, bass)]
    return write('rest', adsr(s, 0.01, 0.1, 0.9, 0.5))


def fx_lit():                      # a lamp lights on the device
    return write('lit', drop(pulse(hz('A5'), secs(0.12), 0.25, 0.25), 0.05) + drop(pulse(hz('E6'), secs(0.16), 0.25, 0.22), 0.06))


def fx_laser():                   # a turret fires
    s = drop(pulse(hz('C7'), secs(0.18), 0.25, 0.3, slide=-4.0), 0.06)
    put(s, drop(nse(secs(0.08), 0.15, 1, 3), 0.02), 0)
    return write('laser', s)


def fx_jump():                    # the span drive kicks in: a long rising sweep
    s = adsr(pulse(hz('C3'), secs(1.2), 0.5, 0.25, slide=3.0), 0.05, 0.2, 0.8, 0.4)
    put(s, adsr(tri(hz('C2'), secs(1.2), 0.35, slide=2.0), 0.05, 0.2, 0.8, 0.4), 0)
    return write('jump', s)


# ---------------------------------------------------------------- music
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


def music():
    """Starfall has no ambience loops: the tunes stand alone. Port (warm, a station's hum), the Long (the span between
    stars: slow and wide), battle (driving), and the title."""
    made = []
    made.append(write('m_port', render(secs(38.4), 16, ['C', 'Am', 'F', 'G', 'C', 'Em', 'F', 'G'] * 2, 41, key='Am', octave=5, sparse=0.3, pad=True), 0.7))
    made.append(write('m_long', render(secs(48.0), 12, ['Dm', 'Bb', 'C', 'Dm', 'F', 'C'] * 2, 42, lead_duty=0.125, lead_vol=0.10, arp=True,
                                       arp_vol=0.04, key='Dm', octave=5, sparse=0.5, pad=True), 0.7))
    made.append(write('m_battle', render(secs(25.6), 16, ['Cm', 'Ab', 'Bb', 'G', 'Cm', 'Ab', 'Eb', 'G'] * 2, 43, lead_vol=0.14, arp_vol=0.05,
                                         bass_vol=0.3, drums=True, octave=5, sparse=0.15, key='Cm'), 0.8))
    made.append(write('m_title', render(secs(32.0), 8, ['Am', 'F', 'C', 'E', 'Am', 'F', 'G', 'E'], 44, lead_duty=0.25, key='Am', octave=5,
                                        sparse=0.25, pad=True), 0.7))
    return made


if __name__ == '__main__':
    fx = [fx_alarm(), fx_dice(), fx_hit(), fx_thud(), fx_miss(), fx_fail(), fx_win(), fx_down(), fx_level(), fx_quest(), fx_crit(),
          fx_trade(), fx_rest(), fx_lit(), fx_laser(), fx_jump()]
    mu = music()
    print('made %d effects and %d music loops in %s' % (len(fx), len(mu), os.path.normpath(OUT)))

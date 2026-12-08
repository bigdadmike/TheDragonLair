"""make_sound.py - synthesises Split Horizon's sounds (owner 2026-11-25: the diehard pass; sound first) as 16-bit mono
WAV files under data/sound/. Standard library only. The game only plays the WAVs; run this again to remake them.

    python tools/make_sound.py
"""
import math
import os
import random
import struct
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'data', 'sound')
RATE = 22050


def write(name, samples):
    os.makedirs(OUT, exist_ok=True)
    peak = max(1e-9, max(abs(s) for s in samples))
    scale = 0.85 / peak if peak > 0.85 else 1.0
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, s * scale)) * 32767)) for s in samples))
    return name + '.wav'


def tone(freq, seconds, volume=0.5, shape='sine', start=0.0):
    out = []
    n = int(seconds * RATE)
    for i in range(n):
        t = start + i / RATE
        f = freq(t) if callable(freq) else freq
        phase = 2 * math.pi * f * t
        if shape == 'square':
            v = 1.0 if math.sin(phase) >= 0 else -1.0
        elif shape == 'saw':
            v = 2 * ((f * t) % 1.0) - 1
        else:
            v = math.sin(phase)
        out.append(v * volume)
    return out


def envelope(samples, attack=0.01, release=0.05):
    n = len(samples)
    a, r = int(attack * RATE), int(release * RATE)
    for i in range(n):
        g = 1.0
        if i < a:
            g = i / max(1, a)
        if i > n - r:
            g = min(g, (n - i) / max(1, r))
        samples[i] *= g
    return samples


def noise(seconds, volume=0.3, seed=1, smooth=0.0):
    r = random.Random(seed)
    out, last = [], 0.0
    for _ in range(int(seconds * RATE)):
        v = r.uniform(-1, 1)
        last = last * smooth + v * (1 - smooth)
        out.append(last * volume)
    return out


def mix(*tracks):
    n = max(len(t) for t in tracks)
    return [sum(t[i] for t in tracks if i < len(t)) for i in range(n)]


def silence(seconds):
    return [0.0] * int(seconds * RATE)


def jackin():
    """An old modem's handshake: dial tones, the carrier, the scrambled screech, then the line goes clean."""
    s = envelope(tone(350, 0.12, 0.3) + silence(0.03) + tone(440, 0.12, 0.3))
    s += envelope(tone(2100, 0.35, 0.35))
    s += envelope(mix(tone(lambda t: 1200 + 900 * math.sin(t * 40), 0.45, 0.3, 'square'), noise(0.45, 0.25, 2)))
    s += envelope(tone(lambda t: 600 + 1800 * (t - 1.1), 0.25, 0.3, 'saw', start=1.1), release=0.15)
    return write('jackin', s)


def jackout():
    return write('jackout', envelope(tone(lambda t: 1400 - 2200 * t, 0.45, 0.4, 'saw'), release=0.2))


def warn():
    """Trace past three quarters: two short high beeps."""
    beep = envelope(tone(1760, 0.07, 0.4, 'square'), 0.003, 0.02)
    return write('warn', beep + silence(0.06) + beep)


def alarm():
    s = []
    for k in range(3):
        s += envelope(tone(880, 0.13, 0.35, 'square')) + envelope(tone(660, 0.13, 0.35, 'square'))
    return write('alarm', s)


def hit():
    """A breaker gets through: a bright rising chord blip."""
    return write('hit', envelope(mix(tone(880, 0.18, 0.25), tone(1320, 0.18, 0.2), tone(lambda t: 1760 + 800 * t, 0.18, 0.15)), release=0.1))


def fail():
    return write('fail', envelope(mix(tone(110, 0.3, 0.4, 'saw'), tone(116, 0.3, 0.3, 'saw')), release=0.12))


def shot():
    burst = noise(0.25, 0.9, 3)
    for i in range(len(burst)):
        burst[i] *= math.exp(-i / (RATE * 0.04))
    thump = [v * math.exp(-i / (RATE * 0.06)) for i, v in enumerate(tone(70, 0.25, 0.8))]
    return write('shot', mix(burst, thump))


def hunter():
    """Something is moving in the net toward you: a low pulse, twice."""
    pulse = [v * math.exp(-i / (RATE * 0.12)) for i, v in enumerate(tone(55, 0.4, 0.8, 'saw'))]
    return write('hunter', pulse + silence(0.15) + pulse)


def spell():
    """A mage's spell from the street: a glassy shimmer."""
    s = mix(*[envelope(tone(f, 0.7, 0.12), 0.05, 0.4) for f in (523, 659, 784, 1046)])
    return write('spell', [v * (0.6 + 0.4 * math.sin(i / RATE * 30)) for i, v in enumerate(s)])


def rain():
    """The board: rain on a window, a slow loop (6 s, crossfaded so the seam does not click)."""
    seconds = 6.0
    base = noise(seconds + 0.5, 0.25, 4, smooth=0.75)
    r = random.Random(5)
    for _ in range(140):                                 # drops
        at = r.randint(0, len(base) - 400)
        for i in range(300):
            base[at + i] += 0.25 * math.exp(-i / 40.0) * r.uniform(-1, 1)
    n, fade = int(seconds * RATE), int(0.5 * RATE)
    loop = base[:n]
    for i in range(fade):
        g = i / fade
        loop[i] = loop[i] * g + base[n + i] * (1 - g)
    return write('rain', [v * 0.6 for v in loop])


def drone():
    """The net: a low synth drone with a slow beat between two detuned voices, a loop of exactly 8 s."""
    seconds = 8.0
    s = mix(tone(55, seconds, 0.2, 'saw'), tone(55.5, seconds, 0.2, 'saw'), tone(110.25, seconds, 0.08), noise(seconds, 0.03, 6, smooth=0.95))
    return write('drone', [v * (0.75 + 0.25 * math.sin(2 * math.pi * i / RATE / 4.0)) for i, v in enumerate(s)])


def click():
    """THE RIG's button: a short mechanical snap, a relay closing (owner 09:33: everything clicks)."""
    snap = envelope(noise(0.012, 0.9, seed=7, smooth=0.2), 0.0005, 0.008)
    thunk = envelope(tone(lambda t: 180 - 2000 * t, 0.035, 0.5, 'square'), 0.001, 0.03)
    return write('click', mix(snap, thunk))


def panel():
    """A screen sliding into the frame: a servo whir that rises and settles, and a latch."""
    whir = envelope(mix(tone(lambda t: 220 + 900 * t, 0.16, 0.18, 'saw'), noise(0.16, 0.08, seed=11, smooth=0.6)), 0.01, 0.06)
    latch = envelope(noise(0.02, 0.7, seed=3, smooth=0.1), 0.0005, 0.015)
    return write('panel', whir + latch)


def win():
    """A run complete: a bright square-wave arpeggio up an A major chord, the old games' level-clear sting."""
    notes = [440.0, 554.37, 659.25, 880.0]
    out = []
    for n, f in enumerate(notes):
        out += envelope(tone(f, 0.09 if n < 3 else 0.32, 0.35, 'square'), 0.002, 0.04 if n < 3 else 0.25)
    return write('win', out)


def buzz():
    """A text arriving: two short buzzes of a phone on a table."""
    one = envelope(mix(tone(160.0, 0.12, 0.45, 'square'), noise(0.12, 0.08, seed=5, smooth=0.5)), 0.004, 0.03)
    return write('buzz', one + silence(0.07) + one)


# ---------------------------------------------------------------- music (THE RIG, owner 2026-11-26 09:33: "AAA circa 1990s")

NOTE = {'A1': 55.0, 'C2': 65.41, 'D2': 73.42, 'E2': 82.41, 'F2': 87.31, 'G2': 98.0, 'A2': 110.0}


def _midi(n):
    return 440.0 * 2 ** ((n - 69) / 12.0)


def _song(chords, bpm, bars_each, seed, rain_level=0.0, dark=False):
    """A loop of synth music, the early-90s way: a filtered saw bass on the eighths, a slow detuned pad, a plucked
    square arpeggio on the sixteenths with an echo, and a closed hat. chords: [(root midi, [chord midi...])]."""
    beat = 60.0 / bpm
    bar = 4 * beat
    total = bar * bars_each * len(chords)
    n = int(total * RATE)
    out = [0.0] * n
    r = random.Random(seed)

    def add(start, samples):
        i0 = int(start * RATE)
        for k, v in enumerate(samples):
            j = (i0 + k) % n                       # wraps round: the echo tails close the loop
            out[j] += v

    def voice(freq, seconds, volume, shape, cutoff=0.0, attack=0.005, release=0.08):
        m = int(seconds * RATE)
        buf, last, ph = [], 0.0, 0.0
        for k in range(m):
            ph += freq / RATE
            if shape == 'saw':
                v = 2 * (ph % 1.0) - 1
            elif shape == 'square':
                v = 1.0 if (ph % 1.0) < 0.5 else -1.0
            else:
                v = math.sin(2 * math.pi * ph)
            if cutoff:
                last += cutoff * (v - last)
                v = last
            buf.append(v * volume)
        return envelope(buf, attack, release)
    t = 0.0
    for root, chord in chords:
        for b in range(bars_each):
            start = t + b * bar
            for e in range(8):                                    # bass, eighths, octave jump on the off-beats
                f = _midi(root - 24 + (12 if e % 2 else 0))
                add(start + e * beat / 2, voice(f, beat / 2 * 0.9, 0.22, 'saw', cutoff=0.08, release=0.05))
            for note in chord:                                    # pad, the whole bar, two detuned saws, very soft
                for det in (-0.12, 0.12):
                    add(start, voice(_midi(note) * (1 + det / 100.0), bar, 0.035, 'saw', cutoff=0.05, attack=0.4, release=0.5))
            arp = [chord[i % len(chord)] + (12 if (i // len(chord)) % 2 else 0) for i in range(16)]
            if dark:
                arp = arp[::2] * 2
            for i, note in enumerate(arp):                        # arpeggio, sixteenths, with a dotted-eighth echo
                pluck = voice(_midi(note + 12), beat / 4 * 0.8, 0.07, 'square', cutoff=0.25, attack=0.002, release=0.06)
                add(start + i * beat / 4, pluck)
                add(start + i * beat / 4 + beat * 0.75, [v * 0.4 for v in pluck])
            for h in range(8):                                    # closed hat on the eighths
                if dark and h % 2 == 0:
                    continue
                add(start + h * beat / 2 + beat / 4, envelope(noise(0.03, 0.06 if h % 2 else 0.04, seed=r.randint(0, 999), smooth=0.0), 0.001, 0.025))
        t += bar * bars_each
    if rain_level:
        rainbed = noise(total, rain_level, 4, smooth=0.75)
        out = [a + b for a, b in zip(out, rainbed)]
    peak = max(1e-9, max(abs(v) for v in out))
    return [v * 0.5 / peak for v in out]                 # music sits at a steady level (the ambient slider sets how loud)


def city():
    """The board's music: a slow synth night in A minor (Am F C G), rain under it. About 20 seconds, it loops."""
    return write('city', _song([(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])], 96, 2, 21, rain_level=0.05))


def net():
    """The net's music: darker and sparser, D minor and B-flat, the arpeggio at half the notes."""
    return write('net', _song([(50, [50, 53, 57]), (46, [46, 50, 53]), (50, [50, 53, 57]), (45, [45, 49, 52])], 108, 2, 33, dark=True))


def theme():
    """The title card's music: the city's chords, faster, brighter."""
    return write('theme', _song([(57, [57, 60, 64, 69]), (53, [53, 57, 60, 65]), (55, [55, 59, 62, 67]), (52, [52, 56, 59, 64])], 112, 2, 7))


def main():
    made = [f() for f in (jackin, jackout, warn, alarm, hit, fail, shot, hunter, spell, rain, drone, click, panel, win, buzz, city, net, theme)]
    print('\n'.join(made))


if __name__ == '__main__':
    main()

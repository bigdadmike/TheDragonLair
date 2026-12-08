"""make_sound.py - synthesises Ashfall's sounds (Doc 1.9.12; the helpers come from Split Horizon 2's) as 16-bit mono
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


def write(name, samples, full=False):
    """full=True (the background loops): the loudest moment is brought up to just under full scale, so the game's ambience
    setting is an honest share of the system volume: 60% plays at 60% of what Windows would play at full (owner 12-01 10:35)."""
    os.makedirs(OUT, exist_ok=True)
    peak = max(1e-9, max(abs(s) for s in samples))
    if full:                                           # all four loops equally loud (rms 0.18); the loud ones peak just under full scale
        rms = max(1e-9, (sum(v * v for v in samples) / len(samples)) ** 0.5)
        scale = min(0.98 / peak, 0.18 / rms)
    else:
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



def decay(samples, tau):
    return [v * math.exp(-i / (RATE * tau)) for i, v in enumerate(samples)]


def click(seed, vol=0.9):
    return decay(noise(0.012, vol, seed), 0.003)


def geiger(name, rate, seed):
    """A Geiger counter: random clicks, more of them the hotter it is."""
    r = random.Random(seed)
    s = silence(1.0)
    t = 0.0
    while t < 0.95:
        t += r.expovariate(rate)
        i = int(t * RATE)
        for k, v in enumerate(click(r.randint(1, 99))):
            if i + k < len(s):
                s[i + k] += v
    return write(name, s)


def dice():
    """A d20 tumbling on a wooden table: a few knocks, closer together, then still."""
    s = silence(0.5)
    for t, v in ((0.0, 0.8), (0.11, 0.6), (0.2, 0.5), (0.26, 0.35), (0.3, 0.25), (0.33, 0.15)):
        knock = mix(decay(tone(420 + 300 * v, 0.06, v * 0.5), 0.015), decay(noise(0.06, v * 0.4, int(t * 100) + 3), 0.01))
        i = int(t * RATE)
        for k, x in enumerate(knock):
            if i + k < len(s):
                s[i + k] += x
    return write('dice', s)


def hit():
    """A blow lands: a thump with a crack in it."""
    return write('hit', mix(decay(tone(lambda t: 120 - 60 * t, 0.3, 0.9), 0.07), decay(noise(0.3, 0.7, 4), 0.02)))


def thud():
    """You take a hit: lower, duller."""
    return write('thud', mix(decay(tone(lambda t: 80 - 30 * t, 0.35, 0.9), 0.09), decay(noise(0.35, 0.3, 5, 0.6), 0.05)))


def miss():
    """A swing through air."""
    return write('miss', envelope(noise(0.25, 0.5, 6, 0.85), 0.08, 0.15))


def fail():
    return write('fail', envelope(mix(tone(110, 0.3, 0.4, 'saw'), tone(116, 0.3, 0.3, 'saw')), release=0.12))


def win():
    """A fight won: three plucked notes going up, a little out of tune, like a salvaged guitar."""
    s = []
    for f in (220, 277, 330):
        s += decay(mix(tone(f, 0.22, 0.5), tone(f * 2.01, 0.22, 0.15)), 0.08)
    return write('win', s + decay(mix(tone(440, 0.6, 0.5), tone(882, 0.6, 0.12)), 0.25))


def down():
    """Everything goes dark: a long falling tone into the floor."""
    return write('down', envelope(mix(tone(lambda t: 300 - 220 * t, 1.1, 0.4, 'saw'), noise(1.1, 0.1, 7, 0.9)), 0.01, 0.6))


def level():
    s = []
    for f in (392, 494, 587, 784):
        s += decay(mix(tone(f, 0.16, 0.45), tone(f * 1.5, 0.16, 0.1)), 0.07)
    return write('level', s)


def quest():
    """A new thread or a done one: a single struck bell."""
    return write('quest', decay(mix(tone(523, 1.2, 0.5), tone(1046 * 1.003, 1.2, 0.2), tone(1569, 1.2, 0.08)), 0.35))


def alarm():
    """Trouble: a hand-cranked siren, short."""
    return write('alarm', envelope(tone(lambda t: 500 + 380 * math.sin(t * 7), 0.9, 0.35, 'saw'), 0.05, 0.25))


def wind():
    """The road: low wind with gusts (loops). 1.9.17: 36 seconds, gusts on three slow unrelated swells, so the ear finds no
    pattern to wait for (owner 12-01 12:21: a short loop "becomes worn")."""
    base = noise(36.0, 0.6, 8, 0.985)
    s = [v * (0.45 + 0.25 * math.sin(i / RATE * 0.31) + 0.18 * math.sin(i / RATE * 0.113 + 1.3) + 0.12 * math.sin(i / RATE * 0.71 + 2.1))
         for i, v in enumerate(base)]
    return write('wind', _seamless(s, 1.5), full=True)

def rain():
    """Rain on canvas and tin (loops). 1.9.17: 30 seconds, the drops never fall in the same order twice in a loop."""
    s = noise(30.0, 0.35, 9, 0.6)
    r = random.Random(10)
    for _ in range(4200):
        i = r.randint(0, len(s) - 400)
        for k, v in enumerate(click(r.randint(1, 9999), r.uniform(0.08, 0.3))):
            s[i + k] += v
    swell = [0.8 + 0.2 * math.sin(i / RATE * 0.21) for i in range(len(s))]
    return write('rain', _seamless([v * g for v, g in zip(s, swell)], 1.5), full=True)

def drone():
    """A Deep Place: something enormous still running, far down (loops)."""
    s = mix(tone(55, 6.0, 0.16), tone(55.4, 6.0, 0.14), tone(110.3, 6.0, 0.05), noise(6.0, 0.05, 11, 0.97))
    return write('drone', _seamless(s), full=True)


def town():
    """A town (loops). 1.9.17: 48 seconds. A soft murmur that rises and falls, and now and then one thing you notice:
    a few hammer strikes at the forge, a dog far off, a cart wheel. Each happens once a loop, at an uneven time, quietly,
    so after a minute in town it is still background (owner 12-01 12:21: the 6-second loop "becomes worn" in 30 seconds)."""
    L = 48.0
    s = noise(L, 0.40, 12, 0.95)
    s = [v * (0.75 + 0.15 * math.sin(i / RATE * 0.17) + 0.10 * math.sin(i / RATE * 0.053 + 0.7)) for i, v in enumerate(s)]
    r = random.Random(13)

    def put(at, sound, gain):
        i = int(at * RATE)
        for k, v in enumerate(sound):
            if i + k < len(s):
                s[i + k] += v * gain
    for start in (5.3, 27.8):                          # the forge: a short run of strikes, twice a loop, never on the beat
        t = start
        for _ in range(r.randint(3, 5)):
            put(t, decay(mix(tone(880 + r.randint(-60, 60), 0.09, 0.22), noise(0.09, 0.18, r.randint(1, 999))), 0.025), 0.55)
            t += r.uniform(0.55, 0.9)
    put(17.4, envelope(tone(lambda x: 600 - 160 * x, 0.13, 0.15, 'saw')), 0.35)          # a dog, far off, once
    put(18.0, envelope(tone(lambda x: 580 - 150 * x, 0.11, 0.13, 'saw')), 0.30)
    t = 38.5                                           # a cart wheel creaking past
    for _ in range(6):
        put(t, envelope(tone(lambda x: 300 + 60 * x, 0.18, 0.06, 'saw'), 0.05, 0.1), 0.5)
        t += 0.42
    return write('town', _seamless(s, 2.0), full=True)

def _seamless(s, fade=0.4):
    """Cross-fade the end into the start so a loop has no click."""
    n = int(fade * RATE)
    for i in range(n):
        a = i / n
        s[i] = s[i] * a + s[-n + i] * (1 - a)
    return s[:-n]


if __name__ == '__main__':
    made = [geiger('geiger1', 4, 21), geiger('geiger2', 14, 22), geiger('geiger3', 45, 23), dice(), hit(), thud(), miss(), fail(), win(), down(),
            level(), quest(), alarm(), wind(), rain(), drone(), town()]
    print('made', len(made), 'sounds in', os.path.normpath(OUT))

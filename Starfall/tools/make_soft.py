"""make_soft.py - Starfall's sound, second pass (Doc SF-15; owner 2026-12-02 09:17: "do the sound treatment also", after
Ashfall 1.9.48: "cleaner ambience... in the background", "music is... a little jarring", "effects... not jarring").

The same tunes and effects as make_chiptune.py (the same seeded melodies, the same calls), played by soft voices: every
square wave becomes a few sine harmonics with a little breath, the stepped triangle a round sine, the noise is filtered,
the attacks are soft; then a low-pass and a small room, and loudness set by RMS so the reader is always on top
(effects about 0.11, music about 0.07, the ambience about 0.05). Two new quiet beds for under the music: a_port (a
station's murmur) and a_long (the ship's hull in the Long). The first set is kept in data/sound/chip (Style: chip).

    python tools/make_soft.py
"""
import math
import os
import random
import shutil
import struct
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_chiptune as chip                                 # noqa: E402

RATE = chip.RATE
OUT = chip.OUT


def soft_pulse(f, n, duty=0.5, vol=0.3, slide=0.0, vib=0.0):
    """A square wave's place, without its edges: the fundamental and two quiet overtones (a narrow pulse is brighter)."""
    harm = (1.0, 0.18, 0.06) if duty >= 0.4 else (1.0, 0.28, 0.12, 0.05)
    out, ph = [0.0] * n, 0.0
    for i in range(n):
        t = i / RATE
        ff = f * (1 + slide * t) * (1 + vib * min(1.0, t * 4) * math.sin(2 * math.pi * 5.0 * t))
        ph += 2 * math.pi * ff / RATE
        out[i] = vol * 0.8 * sum(a * math.sin(ph * (k + 1)) for k, a in enumerate(harm))
    return out


def soft_tri(f, n, vol=0.4, slide=0.0):
    out, ph = [0.0] * n, 0.0
    for i in range(n):
        ph += 2 * math.pi * f * (1 + slide * i / RATE) / RATE
        out[i] = vol * (math.sin(ph) + 0.08 * math.sin(2 * ph))
    return out


def soft_nse(n, vol=0.3, period=1, seed=1):
    r = random.Random(seed)
    out, lp = [0.0] * n, 0.0
    k = 0.15 + 0.5 / max(1, period)                       # a low 'period' was hiss: now a softer, filtered hush
    for i in range(n):
        lp += min(0.6, k) * (r.uniform(-1, 1) - lp)
        out[i] = lp * vol * 0.8
    return out


def soft_adsr(s, a=0.005, d=0.06, sus=0.6, r=0.05):
    return chip_adsr(s, max(a, 0.012), d, sus, max(r, 0.03))


chip_adsr = chip.adsr


def lowpass(s, cutoff, loop=False):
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


def room(s, mix=0.18, loop=False):
    n = len(s)
    out = [0.0] * n
    for d_ms, fb in ((29.7, 0.72), (37.1, 0.70), (41.1, 0.68), (43.7, 0.66)):
        d = int(d_ms * RATE / 1000)
        buf, k = [0.0] * d, 0
        for p in range(2 if loop else 1):
            for i in range(n):
                y = buf[k]
                buf[k] = s[i] + y * fb
                k = (k + 1) % d
                if p == (1 if loop else 0):
                    out[i] += y * 0.25
    return [a * (1 - mix) + b * mix for a, b in zip(s, out)]


def level(s, rms, peak):
    r = math.sqrt(sum(v * v for v in s[::3]) / max(1, len(s[::3])))
    top = max(1e-9, max(abs(v) for v in s))
    g = min(rms / max(1e-9, r), peak / top)
    return [v * g for v in s]


def edges(s, n):
    for i in range(min(n, len(s) // 2)):
        g = (1 - math.cos(math.pi * i / n)) / 2
        s[i] *= g
        s[-1 - i] *= g
    return s


def save(name, s):
    with wave.open(os.path.join(OUT, name + '.wav'), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1.0, min(1.0, v)) * 32767)) for v in s))
    return name


def soft_write(name, s, peak=0.85):
    if name.startswith('m_'):                              # music: a loop, so the filter and the room wrap round
        s = edges(room(lowpass(list(s), 2600, loop=True), 0.22, loop=True), 600)
        return save(name, level(s, 0.07, 0.6))
    s = list(s) + [0.0] * chip.secs(0.25)                  # effects: room for the tail
    s = edges(room(lowpass(s, 3500), 0.15), 200)
    return save(name, level(s, 0.11, 0.6))


def beds():
    """Quiet beds for under the music: a station's murmur (a_port) and the hull in the Long (a_long), seamless loops."""
    made = []
    n = chip.secs(38.4)                                     # as long as m_port, so the mix loops cleanly
    r = random.Random(51)
    s = soft_nse(n, 0.5, 6, 51)
    s = lowpass(s, 500, loop=True)
    for k in range(9):                                      # far-off clanks and a lift's chime
        at = r.randrange(0, n - chip.secs(1))
        f = r.choice((180, 220, 260, 330))
        tone = [0.12 * math.sin(2 * math.pi * f * i / RATE) * math.exp(-i / (0.4 * RATE)) for i in range(chip.secs(1))]
        chip.put(s, tone, at)
    made.append(save('a_port', level(edges(room(s, 0.3, loop=True), 800), 0.045, 0.4)))
    n = chip.secs(48.0)                                     # as long as m_long
    s = [0.0] * n
    for f, a in ((55, 0.5), (110, 0.25), (82.4, 0.15)):     # the drive's hum, breathing slowly
        for i in range(n):
            s[i] += a * math.sin(2 * math.pi * f * i / RATE) * (0.8 + 0.2 * math.sin(2 * math.pi * i / n * 4))
    hush = lowpass(soft_nse(n, 0.3, 4, 52), 300, loop=True)
    s = [x + y for x, y in zip(s, hush)]
    made.append(save('a_long', level(edges(s, 800), 0.05, 0.4)))
    return made


if __name__ == '__main__':
    import time
    t = time.time()
    keep = os.path.join(OUT, 'chip')
    os.makedirs(keep, exist_ok=True)
    for f in os.listdir(OUT):                               # keep the first set once (Style: chip)
        if f.endswith('.wav') and not f.startswith('a_') and not os.path.exists(os.path.join(keep, f)):
            shutil.copy2(os.path.join(OUT, f), os.path.join(keep, f))
    chip.pulse, chip.tri, chip.nse, chip.adsr, chip.write = soft_pulse, soft_tri, soft_nse, soft_adsr, soft_write
    fx = [chip.fx_alarm(), chip.fx_dice(), chip.fx_hit(), chip.fx_thud(), chip.fx_miss(), chip.fx_fail(), chip.fx_win(), chip.fx_down(),
          chip.fx_level(), chip.fx_quest(), chip.fx_crit(), chip.fx_trade(), chip.fx_rest(), chip.fx_lit(), chip.fx_laser(), chip.fx_jump()]
    mu = chip.music()
    bd = beds()
    print('made %d effects, %d music loops, %d beds in %.0fs' % (len(fx), len(mu), len(bd), time.time() - t))

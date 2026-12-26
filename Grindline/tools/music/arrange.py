"""Turns a GRINDLINE score (songs.py) into audio with the instruments in synth.py.

A song is a list of sections (chords per bar plus a flute melody) and a form that plays them in order with
an arrangement for each pass (who leads, whether a second flute harmonises, glockenspiel sparkle, how busy
the band is). Everything is deterministic: the same score always renders the same file.
"""
import math

import numpy as np

import synth as S

CHORD_QUAL = {
    "": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11),
    "dim": (0, 3, 6), "sus4": (0, 5, 7), "6": (0, 4, 7, 9), "add9": (0, 4, 7, 14),
}
ROOT_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def parse_chord(sym):
    s = sym.strip()
    root = ROOT_PC[s[0]]
    i = 1
    if i < len(s) and s[i] in "#b":
        root += 1 if s[i] == "#" else -1
        i += 1
    q = s[i:]
    if q not in CHORD_QUAL:
        raise ValueError(f"unknown chord quality in {sym!r}")
    return root % 12, CHORD_QUAL[q]


def parse_chords(text, meter):
    """'C | Am | Dm G | C' -> [(start_beat, len_beats, root_pc, intervals), ...]"""
    out = []
    bars = [b.strip() for b in text.split("|")]
    for bi, bar in enumerate(bars):
        syms = bar.split()
        each = meter / float(len(syms))
        for k, sym in enumerate(syms):
            r, iv = parse_chord(sym)
            out.append((bi * meter + k * each, each, r, iv))
    return out, len(bars)


def parse_melody(text):
    """'E5/0.5 G5./0.5 r/1 C6+E6/1' -> [(start, dur, [midis], staccato)]"""
    out = []
    t = 0.0
    for tok in text.split():
        name, dur = tok.rsplit("/", 1)
        dur = float(dur)
        stacc = name.endswith(".")
        name = name.rstrip(".")
        if name.lower() != "r":
            out.append((t, dur, [S.note_to_midi(p) for p in name.split("+")], stacc))
        t += dur
    return out, t


def chord_at(chords, beat):
    for c in chords:
        if c[0] <= beat + 1e-6 < c[0] + c[1]:
            return c
    return chords[-1]


def chord_tones(root, iv, lo, hi):
    pcs = {(root + i) % 12 for i in iv}
    return [m for m in range(lo, hi + 1) if m % 12 in pcs]


def voicing(root, iv, center=64):
    """Three close chord tones around `center` (MIDI), root-position-ish for a sweet uke sound."""
    tones = chord_tones(root, iv[:3], center - 7, center + 9)
    if len(tones) < 3:
        tones = chord_tones(root, iv, center - 9, center + 12)
    best = sorted(tones, key=lambda m: abs(m - center))[:3]
    return sorted(best)


def bass_note(root, lo=40):
    m = lo + ((root - lo) % 12)
    return m


class Mixer:
    """Collects notes per track; each track has a pan and a reverb send."""

    TRACKS = {
        "flute": (0.06, 0.26, 0.62), "flute2": (-0.32, 0.30, 0.40), "glock": (0.34, 0.38, 1.30),
        "pluck": (-0.26, 0.22, 1.00), "bass": (0.0, 0.06, 0.95), "kick": (0.0, 0.03, 0.90),
        "shaker": (0.42, 0.10, 2.40), "snap": (-0.18, 0.22, 1.50), "wood": (0.28, 0.15, 0.90),
        "sleigh": (0.36, 0.20, 1.20), "rain": (0.0, 0.0, 1.0),
    }

    def __init__(self, n):
        self.n = n
        self.buf = {k: np.zeros(n) for k in self.TRACKS}

    def add(self, track, start_s, sig):
        i = int(round(start_s * S.SR))
        if i >= self.n or i < 0:
            return
        e = min(self.n, i + len(sig))
        self.buf[track][i:e] += sig[: e - i]

    def mixdown(self):
        L = np.zeros(self.n)
        R = np.zeros(self.n)
        send = np.zeros(self.n)
        for k, (pan, rv, gain) in self.TRACKS.items():
            x = self.buf[k] * gain
            a = (pan + 1.0) * math.pi / 4.0
            L += x * math.cos(a)
            R += x * math.sin(a)
            send += x * rv
        wetL = S.reverb(send, 0.80, (29.7, 37.1, 41.1, 43.7))
        wetR = S.reverb(send, 0.80, (31.3, 35.9, 40.3, 44.9))
        L += wetL * 0.55
        R += wetR * 0.55
        return np.stack([L, R], axis=1)


def render(song, seed=1):
    rng = np.random.default_rng(seed)
    bpm = float(song["bpm"])
    meter = int(song.get("meter", 4))
    spb = 60.0 / bpm
    swing = float(song.get("swing", 0.0))
    style = song.get("style", "bounce")

    # lay the form out in beats
    plan = []
    beat0 = 0.0
    for sec_id, opts in song["form"]:
        sec = song["sections"][sec_id]
        chords, nbars = parse_chords(sec["chords"], meter)
        mel_txt = opts.get("melody") or sec.get("melody") or ""
        mel, mel_len = parse_melody(mel_txt) if mel_txt else ([], nbars * meter)
        if mel_txt and abs(mel_len - nbars * meter) > 1e-6:
            raise ValueError(f"{song['id']} section {sec_id}: melody has {mel_len} beats, chords have {nbars * meter}")
        plan.append((beat0, sec_id, chords, nbars, mel, opts))
        beat0 += nbars * meter
    total_beats = beat0
    loop_s = total_beats * spb
    tail_s = 4.0
    n = int((loop_s + tail_s) * S.SR) + 1
    mx = Mixer(n)

    def t_of(beat):
        frac = beat - math.floor(beat)
        if swing and abs(frac - 0.5) < 1e-6:
            beat += swing * 0.5
        return beat * spb + rng.normal(0.0, 0.004)

    for b0, sec_id, chords, nbars, mel, opts in plan:
        inten = int(opts.get("band", 1))
        lead = opts.get("lead", "flute")
        # ---- melody and its partners
        for (st, du, ms, stacc) in mel:
            vel = float(np.clip(rng.normal(1.0, 0.06), 0.8, 1.15)) * opts.get("lead_vel", 1.0)
            on_beat = abs(st - round(st)) < 1e-6
            if on_beat and int(round(st)) % meter == 0:
                vel *= 1.06
            for m in ms:
                mm = m + 12 * opts.get("lead_oct", 0)
                if lead == "flute":
                    mx.add("flute", t_of(b0 + st), S.flute(mm, du * spb, vel, rng, stacc=stacc))
                elif lead == "glock":
                    mx.add("glock", t_of(b0 + st), S.glock(mm + 12, du * spb, vel * 1.25, rng))
                elif lead == "both":
                    mx.add("flute", t_of(b0 + st), S.flute(mm, du * spb, vel, rng, stacc=stacc))
                    mx.add("glock", t_of(b0 + st), S.glock(mm + 12, du * spb, vel * 0.7, rng))
            if opts.get("harm") and ms:
                c = chord_at(chords, st)
                top = max(ms) + 12 * opts.get("lead_oct", 0)
                cands = [x for x in chord_tones(c[2], c[3], top - 9, top - 3)]
                if cands:
                    h = max(cands)
                    mx.add("flute2", t_of(b0 + st) + 0.008, S.flute(h, du * spb, vel * 0.62, rng, stacc=stacc, bright=0.7))
            if opts.get("glock_double") and ms and lead != "glock" and du >= 0.5:
                mx.add("glock", t_of(b0 + st), S.glock(max(ms) + 12, du * spb, vel * 0.55, rng))

        # ---- band, bar by bar
        for (cs, cl, root, iv) in chords:
            cb = b0 + cs
            vc = voicing(root, iv, int(opts.get("voice_center", 64)))
            bn = bass_note(root, int(song.get("bass_lo", 40)))
            fifth = bn + 7 if bn + 7 <= 55 else bn - 5
            beats = [cb + k for k in range(int(round(cl)))]
            if opts.get("tacet"):
                continue
            # bass
            if inten >= 1 or style in ("waltz", "carol"):
                if style == "pulse":
                    for k in range(int(cl * 2)):
                        m = bn + (12 if k % 4 == 2 else 0)
                        mx.add("bass", t_of(cb + k * 0.5), S.bass(m, 0.5 * spb, 0.85, rng, stacc=True))
                elif style == "waltz":
                    for k, bb in enumerate(beats):
                        if (bb - b0) % meter == 0:
                            mx.add("bass", t_of(bb), S.bass(bn if ((bb - b0) // meter) % 2 == 0 else fifth, 1.0 * spb, 0.95, rng))
                elif style == "lofi":
                    for k, bb in enumerate(beats):
                        rel = (bb - b0) % meter
                        if rel == 0:
                            mx.add("bass", t_of(bb), S.bass(bn, 1.4 * spb, 0.95, rng))
                    if cl >= 4:
                        mx.add("bass", t_of(cb + 2.5), S.bass(bn, 1.0 * spb, 0.7, rng))
                else:
                    for k, bb in enumerate(beats):
                        rel = (bb - b0) % meter
                        if rel == 0:
                            mx.add("bass", t_of(bb), S.bass(bn, 1.0 * spb, 0.95, rng, stacc=(style == "bounce")))
                        elif rel == 2 and meter == 4:
                            mx.add("bass", t_of(bb), S.bass(fifth, 1.0 * spb, 0.8, rng, stacc=(style == "bounce")))
                        elif style == "carol" and meter == 3 and rel == 0:
                            pass
            # chords on the pluck
            if style == "uke" or (style in ("bounce", "carol") and inten >= 2):
                pat = [vc[0], vc[1], vc[2], vc[1]]
                for k in range(int(cl * 2)):
                    m = pat[k % 4] + (12 if (k % 8) in (4,) else 0)
                    v = 0.75 if k % 2 == 0 else 0.55
                    mx.add("pluck", t_of(cb + k * 0.5), S.pluck(m, 0.5 * spb, v * (0.8 if inten < 1 else 1.0), rng))
            elif style in ("bounce", "carol", "pulse"):
                for bb in beats:
                    rel = (bb - b0) % meter
                    if (meter == 4 and rel in (1, 3)) or (meter == 3 and rel in (1, 2)):
                        off = 0.5 if style == "pulse" else 0.0
                        for j, m in enumerate(vc):
                            mx.add("pluck", t_of(bb + off) + j * 0.012, S.pluck(m, 0.5 * spb, 0.62, rng))
            elif style == "waltz":
                for bb in beats:
                    rel = (bb - b0) % meter
                    if rel in (1, 2):
                        for j, m in enumerate(vc):
                            mx.add("pluck", t_of(bb) + j * 0.010, S.pluck(m, 0.8 * spb, 0.55, rng))
            elif style == "lofi":
                for j, m in enumerate(vc + [vc[0] + 12]):
                    mx.add("pluck", t_of(cb) + j * 0.030, S.pluck(m, cl * spb, 0.6, rng, bright=0.6))
                if cl >= 4:
                    for j, m in enumerate(vc):
                        mx.add("pluck", t_of(cb + 2.5) + j * 0.025, S.pluck(m, 1.5 * spb, 0.42, rng, bright=0.6))
            # glockenspiel sparkle: chord tones up high, one per beat
            if opts.get("sparkle"):
                hi = chord_tones(root, iv[:3], 79, 91)
                for k, bb in enumerate(beats):
                    if hi:
                        mx.add("glock", t_of(bb), S.glock(hi[(k * 2 + int(bb)) % len(hi)], 1.0 * spb, 0.42, rng))
            # percussion
            if inten >= 1 and not opts.get("no_perc"):
                for bb in beats:
                    rel = (bb - b0) % meter
                    if style == "waltz":
                        mx.add("shaker", t_of(bb), S.shaker(0.8 if rel == 0 else 0.55, rng))
                        if inten >= 2 and rel == 0:
                            mx.add("kick", t_of(bb), S.kick(0.55, rng))
                        continue
                    if style == "carol" and meter == 3:
                        mx.add("sleigh", t_of(bb), S.sleigh(0.9 if rel == 0 else 0.6, rng))
                        if rel == 0:
                            mx.add("kick", t_of(bb), S.kick(0.5, rng))
                        continue
                    if rel == 0 or (rel == 2 and style != "lofi"):
                        mx.add("kick", t_of(bb), S.kick(0.75 if style != "uke" else 0.5, rng))
                    if style == "lofi" and rel == 2:
                        mx.add("snap", t_of(bb), S.snap(0.6, rng))
                    elif rel in (1, 3) and style in ("bounce", "pulse", "carol"):
                        mx.add("snap", t_of(bb), S.snap(0.8, rng))
                    if style == "carol":
                        mx.add("sleigh", t_of(bb), S.sleigh(1.0 if rel in (1, 3) else 0.6, rng))
                    if style == "pulse":
                        mx.add("wood", t_of(bb), S.woodblock(0.9 if rel == 0 else 0.6, rng, high=(rel % 2 == 0)))
                    for half in (0.0, 0.5):
                        if style == "lofi" and half == 0.0 and rel != 0:
                            continue
                        mx.add("shaker", t_of(bb + half), S.shaker(0.75 if half else 0.45, rng))
                if style == "lofi" and cl >= 4:
                    mx.add("kick", t_of(cb + 2.5), S.kick(0.45, rng))

    if song.get("rain"):
        mx.buf["rain"] += S.rain(n, rng)

    st = mx.mixdown()
    # loop: fold the tail back onto the start so the end flows into the beginning with no gap
    L = int(round(loop_s * S.SR))
    out = st[:L].copy()
    tail = st[L:]
    k = min(len(tail), L)
    out[:k] += tail[:k]
    # master: level to about -18 dBFS RMS, gentle soft clip, peaks under -1 dBFS
    rms = float(np.sqrt(np.mean(out ** 2))) + 1e-9
    out *= (10 ** (-18.0 / 20.0)) / rms
    out = S.soft_clip(out, 1.15) * 0.97
    pk = float(np.max(np.abs(out)))
    if pk > 0.89:
        out *= 0.89 / pk
    return out, {"seconds": round(loop_s, 2), "bars": sum(p[3] for p in plan), "bpm": bpm, "meter": meter}

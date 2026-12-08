"""ashfall_ansi.py - Ashfall's cut scenes in the same ANSI engine as Starfall's (Dexter, 2026-12-02; owner 15:00 "Ashfall
needs the same treatment"; Doc 15:03). Uses ansi_core.py (the engine: 24-bit cell colour for light, braille dots for thin
lines; a copy of Starfall's starfall_ansi.py so this folder stands alone). Every caption is a line already in Ashfall's
own data (weather.json, tutorial and module text), quoted as it is; the title's subline is Shakespeare's to give.

    python ashfall_ansi.py list | play SCENE [fps] | frame SCENE N
    scene(name) -> (frames, fps, about)   cutscene_tk.CutScene can play them with A = ashfall_ansi.
"""
import math
import sys

from . import ansi_core as C
from .ansi_core import Frame, W, H, SW, SH, rgb, mix, add, fade, caption, _hash, fbm, to_ansi

ASH_W, ASH_H = 193, 26
ASH_ROWS = ['0000000000000000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000', '0006000000ff00001000c0001ffc000018000008000002000', '000700000381c0001000c000180000001c000008000002000', '000f0000060000001000c000100000003c000008000002000', '000d8000060000001000c0001000000036000008000002000', '00198000040000001000c0001000000066000008000002000', '00188000040000001000c0001000000062000008000002000', '0010c000040000001000c0001000000043000008000002000', '0030c000060000001000c00010000000c3000008000002000', '00304000070000001000c00010000000c1000008000002000', '0020600003c000001000c0001000000081800008000002000', '0060600000f800001fffc0001ff8000181800008000002000', '00603000001f00001000c0001000000180c00008000002000', '00c03000000380001000c0001000000300c00008000002000', '00c030000000c0001000c0001000000300c00008000002000', '00fff800000040001000c00010000003ffe00008000002000', '01801800000060001000c0001000000600600008000002000', '01800c00000060001000c0001000000600300008000002000', '01000c00000060001000c0001000000400300008000002000', '03000c00000040001000c0001000000c00300008000002000', '030006000400c0001000c0001000000c00180008000002000', '06000600070380001000c0001000001800180008000002000', '0600020001ff00001000c000100000180008000fff0003ffc', '0000000000100000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000']

TIN, TIN_LOW, RUST, OLIVE, GLOW_G, EMBER = rgb('#8d949c'), rgb('#3b3a36'), rgb('#9a4a22'), rgb('#5a5c38'), rgb('#7dff6a'), rgb('#ffb066')
INKA, DUST = rgb('#e9dcc0'), rgb('#b7a88c')


def sky(fr, top, low, seed=2, haze=None, drift=0.0):
    """The tin sky: a flat grey-blue fading to a dusty horizon, with slow bands of haze."""
    for y in range(H):
        base = mix(top, low, (y / float(H - 1)) ** 1.2)
        for x in range(W):
            c = base
            if haze is not None:
                n = fbm(x / 30.0 + drift, y / 5.0, seed, 3)
                c = mix(c, haze, max(0.0, n - 0.45) * 0.9)
            fr.bg[y][x] = c


def ground(fr, y0, near, far, seed=5):
    """Flat waste from y0 (cells) down: far colour at the horizon to near at the foot, with grit."""
    for y in range(int(y0), H):
        k = max(0.0, (y - y0) / float(max(1, H - y0)))
        for x in range(W):
            g = _hash(x, y, seed) * 0.12
            fr.bg[y][x] = mix(mix(far, near, k ** 0.8), rgb('#000000'), g)


def ruins(fr, y0, seed=3, colour=None, density=1.0):
    """A skyline of broken towers along y0 (cells): thin outlines with jagged tops and a few dark windows."""
    colour = colour or rgb('#2a2a2e')
    x = 0
    k = 0
    while x < SW:
        w = 6 + int(_hash(k, 1, seed) * 18)
        h = int((6 + _hash(k, 2, seed) * 34) * density)
        if _hash(k, 3, seed) < 0.75:
            bx, by = x, y0 * 4
            top = by - h
            jag = [(bx, by), (bx, top + int(_hash(k, 4, seed) * 6)), (bx + w * 0.4, top), (bx + w * 0.6, top + 5 * _hash(k, 5, seed)),
                   (bx + w, top + int(_hash(k, 6, seed) * 9)), (bx + w, by)]
            fr.poly(jag, colour, light=mix(colour, rgb('#6a6560'), 0.5), fill=mix(colour, rgb('#000000'), 0.2), density=4)
        x += w + int(_hash(k, 7, seed) * 8)
        k += 1


def ash_fall(fr, t, n=90, seed=11, colour=None):
    """Ash drifting down and sideways: small grey dots on the braille layer."""
    colour = colour or rgb('#a8a49c')
    for i in range(n):
        x = (_hash(i, 1, seed) * SW + t * (6 + 8 * _hash(i, 2, seed))) % SW
        y = (_hash(i, 3, seed) * SH + t * (10 + 14 * _hash(i, 4, seed))) % SH
        fr.dot(x, y, mix(rgb('#202020'), colour, 0.4 + 0.6 * _hash(i, 5, seed)))


def walker(fr, x, y, t, colour=None, s=1.0):
    """A small figure walking, in dots: head, body, a pack, legs that swing."""
    colour = colour or rgb('#cfc2a6')
    ph = math.sin(t * 6)
    fr.line(x, y - 14 * s, x, y - 6 * s, colour)
    fr.arc(x, y - 16 * s, 1.6 * s, 0, 6.283, colour)
    fr.line(x, y - 6 * s, x + 3 * ph * s, y, colour)
    fr.line(x, y - 6 * s, x - 3 * ph * s, y, colour)
    fr.line(x, y - 12 * s, x + 3 * s, y - 8 * s - 2 * ph * s, colour)
    fr.poly([(x - 1, y - 13 * s), (x - 4 * s, y - 12 * s), (x - 4 * s, y - 7 * s), (x - 1, y - 7 * s)], mix(colour, rgb('#000000'), 0.4))


# ---------------------------------------------------------------- scenes
def sc_title(t, who=''):
    fr = Frame()
    sky(fr, rgb('#4a5058'), rgb('#7a6a52'), haze=rgb('#a08060'), drift=t * 0.02)
    fr.glow(W * 0.72, H * 0.62, 40, rgb('#3a6a2a'), 0.35 + 0.1 * math.sin(t))          # the Glow on the horizon
    ground(fr, H * 0.68, rgb('#2a2622'), rgb('#5a4e40'))
    ruins(fr, int(H * 0.68), seed=3, colour=rgb('#26262a'))
    ash_fall(fr, t, 110)
    ox, oy = (SW - ASH_W) // 2, int(SH * 0.30) - ASH_H // 2
    sweep = (t * 60) % (ASH_W + 120) - 60
    fr.bits(ASH_ROWS, ASH_W, ox, oy, lambda x, y: mix(mix(INKA, EMBER, y / float(ASH_H)), rgb('#ffffff'), max(0.0, 1 - abs(x - sweep) / 14.0)))
    for sx in range(ox - 10, ox + ASH_W + 10):
        k = 1 - abs(sx - SW / 2) / (ASH_W / 2 + 10)
        if k > 0:
            fr.dot(sx, oy + ASH_H + 6, mix(rgb('#3a3028'), EMBER, k ** 1.6))
    return fr


def sc_vault(t, who=''):
    """The vault door from inside: a round door, the hand-wheel turning, the seam of daylight, then it gives."""
    fr = Frame()
    for y in range(H):
        for x in range(W):
            fr.bg[y][x] = mix(rgb('#0c0d0e'), rgb('#1c1e20'), 1 - abs(y - H / 2) / (H / 2.0))
    cx, cy, R = SW * 0.5, SH * 0.46, 54
    opening = max(0.0, min(1.0, (t - 4.0) / 2.5))
    for ring, col in ((R, rgb('#8a8e94')), (R - 4, rgb('#5a5e64')), (R + 6, rgb('#3a3c40'))):
        fr.arc(cx, cy, ring, 0, 6.283, col)
    for k in range(12):                                       # the bolts round the rim
        a = k / 12.0 * 6.283
        fr.arc(cx + math.cos(a) * (R - 9), cy + math.sin(a) * (R - 9), 2, 0, 6.283, rgb('#9aa0a6'))
    spin = min(t, 4.0) * 1.1
    for k in range(4):                                        # the hand-wheel turning
        a = spin + k * 1.5708
        fr.line(cx, cy, cx + math.cos(a) * 22, cy + math.sin(a) * 22, rgb('#c8b27a'))
    fr.arc(cx, cy, 22, 0, 6.283, rgb('#c8b27a'))
    fr.arc(cx, cy, 4, 0, 6.283, rgb('#e8d4a0'))
    if t > 2.5:                                               # the seam of daylight, then the light pouring in
        k = min(1.0, (t - 2.5) / 1.5)
        for a in [i / 160.0 * 6.283 for i in range(160)]:
            fr.dot(cx + math.cos(a) * (R + 1), cy + math.sin(a) * (R + 1), mix(rgb('#3a3c40'), rgb('#fff2cc'), k))
        fr.glow(cx / 2, cy / 4, 28 * k + 60 * opening, rgb('#fff0c8'), 0.25 * k + 0.6 * opening)
    caption(fr, 'I turn the hand-wheel. The door gives.', t, start=1.2, colour=INKA)
    return fr


def sc_road(t, who=''):
    """The first road: the tin sky, a straight road to the horizon, pylons leaning, a lone walker, dust."""
    fr = Frame()
    sky(fr, rgb('#8a9098'), rgb('#b8ae9a'), haze=rgb('#c8bca4'), drift=t * 0.03)
    hy = H * 0.52
    ground(fr, hy, rgb('#4a4032'), rgb('#8a7c64'))
    ruins(fr, int(hy), seed=8, colour=rgb('#6c6a68'), density=0.45)
    vx, vy = SW * 0.5, hy * 4
    for side in (-1, 1):                                      # the road's edges and its broken centre line
        fr.line(vx, vy, vx + side * SW * 0.55, SH, rgb('#3a342a'), rgb('#6a5e4c'), step=0.6)
    for k in range(12):
        z = ((k + t * 0.6) % 12) / 12.0
        y0 = vy + (SH - vy) * z ** 2
        y1 = vy + (SH - vy) * (z + 0.03) ** 2
        fr.line(vx, y0, vx, min(SH - 1, y1), rgb('#d8c898'))
    for k, px in enumerate((0.18, 0.30, 0.74, 0.86)):          # pylons, leaning, wires sagging between
        x, lean = SW * px, (k - 1.5) * 2
        fr.line(x, vy + 4, x + lean, vy - 34 + k * 3, rgb('#3a3632'))
        fr.line(x + lean - 5, vy - 30 + k * 3, x + lean + 5, vy - 31 + k * 3, rgb('#3a3632'))
    for i in range(40):
        x = (_hash(i, 1, 4) * SW - t * (10 + 20 * _hash(i, 2, 4))) % SW
        fr.dot(x, vy + _hash(i, 3, 4) * (SH - vy), mix(rgb('#8a7c64'), rgb('#d8ccb0'), _hash(i, 5, 4)))
    walker(fr, SW * 0.5 + 6, SH * 0.82 - min(t, 7) * 3, t, s=1.4 - min(t, 7) * 0.05)
    caption(fr, 'The sky is the colour of old tin, and nothing falls from it. A good day for walking.', t, start=1.5, colour=INKA)
    return fr


def sc_glow(t, who=''):
    """The Glow: a green light that breathes over a crater field, curtains of it rising, ground glittering."""
    fr = Frame()
    sky(fr, rgb('#0e1210'), rgb('#1a2416'), haze=rgb('#2a4a22'), drift=t * 0.05)
    hy = H * 0.62
    ground(fr, hy, rgb('#141810'), rgb('#26301e'))
    for k in range(5):                                        # curtains of light rising and swaying
        x0 = SW * (0.15 + 0.17 * k)
        for i in range(70):
            y = hy * 4 - i * 1.4
            x = x0 + math.sin(i * 0.08 + t * 1.3 + k) * (8 + i * 0.12)
            a = (1 - i / 70.0) * (0.5 + 0.5 * math.sin(t * 2 + k * 1.7))
            fr.dot(x, y, mix(rgb('#0e1a0c'), GLOW_G, a))
    pulse = 0.5 + 0.5 * math.sin(t * 1.6)
    fr.glow(W * 0.5, hy - 1, 45, rgb('#2f7a24'), 0.25 + 0.25 * pulse)
    for k in range(6):                                        # craters
        cx, cy = SW * (0.1 + 0.16 * k), hy * 4 + 12 + _hash(k, 1, 9) * 40
        fr.arc(cx, cy, 6 + 8 * _hash(k, 2, 9), 3.3, 6.1, mix(rgb('#304020'), GLOW_G, 0.3 * pulse))
    for i in range(60):                                       # the ground glitters
        if _hash(i, int(t * 8), 5) > 0.7:
            fr.dot(_hash(i, 1, 6) * SW, hy * 4 + _hash(i, 2, 6) * (SH - hy * 4), GLOW_G)
    caption(fr, 'You hear the Glow singing. It is not a nice song.', t, start=1.8, colour=rgb('#c8f0b0'))
    return fr


def sc_deep(t, who=''):
    """A Deep Place: a corridor going down into the dark, dead lamps, and eyes that open."""
    fr = Frame()
    for y in range(H):
        for x in range(W):
            fr.bg[y][x] = rgb('#060606')
    vx, vy = SW * 0.5, SH * 0.42
    for k in range(9):                                        # receding frames of the corridor
        z = ((k + t * 0.25) % 9) / 9.0
        s = 0.06 + z ** 1.8 * 1.1
        w, h = SW * 0.5 * s, SH * 0.5 * s
        col = mix(rgb('#0a0a0a'), rgb('#5a5650'), z)
        pts = [(vx - w, vy - h), (vx + w, vy - h), (vx + w, vy + h * 1.2), (vx - w, vy + h * 1.2)]
        fr.poly(pts, col)
        if k % 2 == 0:                                        # a dead lamp on each frame, now and then a flicker
            on = _hash(k, int(t * 5), 3) > 0.93
            fr.dot(vx, vy - h + 2, rgb('#ffd890') if on else mix(col, rgb('#2a2620'), 0.5))
            if on:
                fr.glow(vx / 2, (vy - h + 2) / 4, 6, rgb('#ffd890'), 0.4)
    if t > 3.0:                                               # the eyes
        blink = (t * 1.3) % 3.0 < 2.7
        if blink:
            for dx in (-5, 5):
                fr.dot(vx + dx, vy + 2, rgb('#ff4030'))
                fr.dot(vx + dx + 1, vy + 2, rgb('#ff4030'))
            fr.glow(vx / 2, vy / 4, 4, rgb('#ff3020'), 0.25)
    caption(fr, 'The old pump-engine of the Deep Place, woken, eight-armed and slow, wearing a crown of dead lamps.', t, start=3.4, colour=INKA)
    return fr


def sc_lamp(t, who=''):
    """The Last Lamp: warm and loud, a long bar, the tin lantern over it that is never lit, swinging a little."""
    fr = Frame()
    for y in range(H):
        for x in range(W):
            fr.bg[y][x] = mix(rgb('#1a100a'), rgb('#3a2414'), (y / float(H)) ** 0.7)
    fr.glow(W * 0.2, H * 0.55, 30, rgb('#ff8a3a'), 0.35 + 0.05 * math.sin(t * 9))   # the hearth
    fr.glow(W * 0.85, H * 0.45, 22, rgb('#ffb060'), 0.25 + 0.04 * math.sin(t * 7 + 1))
    by = SH * 0.62
    fr.line(SW * 0.30, by, SW * 0.95, by, rgb('#8a5a32'))     # the bar
    fr.line(SW * 0.30, by + 1, SW * 0.95, by + 1, rgb('#4a2a14'))
    for k in range(7):                                        # bottles on the shelf behind, catching light
        x = SW * (0.40 + 0.07 * k)
        fr.line(x, by - 34, x, by - 26, mix(rgb('#5a3a1a'), rgb('#d8a060'), _hash(k, 1, 2)))
    for k, x in enumerate((0.36, 0.52, 0.66, 0.82)):          # drinkers at the bar, in silhouette
        X = SW * x
        sway = math.sin(t * 1.5 + k) * 1.2
        rim = mix(rgb('#3a2414'), rgb('#ffb066'), 0.35 + 0.15 * math.sin(t * 9 + k))
        fr.arc(X + sway, by - 18, 3, 0, 6.283, rim)
        fr.poly([(X - 5 + sway, by - 14), (X + 5 + sway, by - 14), (X + 6, by), (X - 6, by)], rgb('#2a180c'), light=rim)
    lx, ly = SW * 0.62, SH * 0.12                             # the tin lantern, never lit, on its chain
    a = math.sin(t * 1.1) * 0.12
    ex, ey = lx + math.sin(a) * 30, ly + math.cos(a) * 30
    fr.line(lx, ly - 30 + 30, ex, ey, rgb('#7a7068'))
    fr.poly([(ex - 5, ey), (ex + 5, ey), (ex + 6, ey + 12), (ex - 6, ey + 12)], rgb('#9a948c'), light=rgb('#d8d2c8'))
    fr.line(ex - 4, ey + 6, ex + 4, ey + 6, rgb('#5a5650'))
    caption(fr, 'The Last Lamp is warm and loud. A tin lantern hangs over the bar, never lit: they say it went out when the old world did.', t, start=1.2, colour=INKA)
    return fr


SCENES = {
    'title': (sc_title, 7.0, 'The title over a ruined skyline, ash falling, the Glow on the horizon.'),
    'vault': (sc_vault, 8.0, 'The vault door from inside: the hand-wheel turns, daylight at the seam, then it gives.'),
    'road': (sc_road, 8.0, 'The first road under the tin sky: pylons, dust, a lone walker.'),
    'glow': (sc_glow, 7.0, 'The Glow: green curtains over a crater field.'),
    'deep': (sc_deep, 7.0, 'A Deep Place: a corridor into the dark, dead lamps, and eyes.'),
    'lamp': (sc_lamp, 7.0, 'The Last Lamp tavern: the hearth, the bar, the tin lantern that is never lit.'),
}


def scene(name, fps=12, who=''):
    fn, secs, about = SCENES[name]
    n = int(secs * fps)
    out = []
    for i in range(n):
        t = i / float(fps)
        k = min(1.0, t / 0.6, (secs - t) / 0.5)
        out.append(fade(fn(t, who).cells(), k))
    return out, fps, about


if __name__ == '__main__':
    import time
    a = sys.argv
    if len(a) < 2 or a[1] == 'list':
        for k, v in SCENES.items():
            print('%-6s %4.1fs  %s' % (k, v[1], v[2]))
    elif a[1] == 'frame':
        sys.stdout.write(to_ansi(SCENES[a[2]][0](int(a[3]) / 12.0).cells()))
    elif a[1] == 'play':
        fps = int(a[3]) if len(a) > 3 else 12
        frames, fps, _ = scene(a[2], fps)
        if sys.platform == 'win32':
            import os
            os.system('')
        sys.stdout.write('\x1b[?25l\x1b[2J')
        try:
            for f in frames:
                t0 = time.time()
                sys.stdout.write('\x1b[H' + to_ansi(f))
                sys.stdout.flush()
                time.sleep(max(0.0, 1.0 / fps - (time.time() - t0)))
        finally:
            sys.stdout.write('\x1b[0m\x1b[?25h\n')

"""starfall_ansi.py - Starfall's cut scenes drawn in 24-bit ANSI (Dexter, 2026-12-02; owner 13:48: "better slimmer
more character like graphics ... ansi cut scenes ... sleek polished space like, and not just blocks").

Pure standard library, no images. A frame is a grid of character cells (W x H). Each cell has a background colour,
which makes smooth gradients and glow, and a foreground glyph. Fine shapes are drawn on a BRAILLE layer: every cell
holds 2 x 4 dots, so lines, hulls and rings are 2 dots wide by 4 tall per cell, thin and smooth, not blocks.

    python starfall_ansi.py list               the scenes
    python starfall_ansi.py play SCENE [fps]   play one in a 24-bit terminal (Windows Terminal, most Linux/macOS)
    python starfall_ansi.py frame SCENE N      print one frame

For the game: scene(name) gives (frames, fps, caption); each frame is a list of rows, each row a list of cells
(glyph, fg '#rrggbb', bg '#rrggbb'). cutscene_tk.py plays them in a Tk window. Every caption is a line already in
the game's own text, or {ship}, which the game fills.
"""
import math
import sys

W, H = 120, 34                      # cells; the braille layer is 240 x 136 dots
SW, SH = W * 2, H * 4
BRAILLE = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))   # [row][col] -> bit

# ---------------------------------------------------------------- colour
def rgb(h):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hx(c):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def add(a, b, k=1.0):
    return (min(255, a[0] + b[0] * k), min(255, a[1] + b[1] * k), min(255, a[2] + b[2] * k))


SPACE_TOP, SPACE_LOW = rgb('#03040b'), rgb('#0a0f22')
GOLD, AMBER, ICE, STEEL = rgb('#e8c87a'), rgb('#ffb347'), rgb('#9fd8ff'), rgb('#7f8aa3')
HULL_LIT, HULL_DARK, CYAN, RED = rgb('#d9e2f2'), rgb('#3a4458'), rgb('#4ff0ff'), rgb('#ff4a5a')


# ---------------------------------------------------------------- noise (seeded, smooth)
def _hash(x, y, s):
    n = (x * 374761393 + y * 668265263 + s * 2147483647) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0


def noise(x, y, s=0):
    xi, yi = int(math.floor(x)), int(math.floor(y))
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b = _hash(xi, yi, s), _hash(xi + 1, yi, s)
    c, d = _hash(xi, yi + 1, s), _hash(xi + 1, yi + 1, s)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x, y, s=0, octaves=4):
    t, amp, f, norm = 0.0, 1.0, 1.0, 0.0
    for i in range(octaves):
        t += noise(x * f, y * f, s + i * 17) * amp
        norm += amp
        amp *= 0.5
        f *= 2.0
    return t / norm


# ---------------------------------------------------------------- a frame
class Frame:
    def __init__(self):
        self.bg = [[SPACE_TOP] * W for _ in range(H)]
        self.ch = [[' '] * W for _ in range(H)]
        self.fg = [[STEEL] * W for _ in range(H)]
        self.dots = {}                          # (sx, sy) -> colour, the braille layer

    # backgrounds and light
    def space(self, seed=1, neb=None, drift=0.0, depth=1.0):
        """Deep space: a dark vertical gradient, and a soft nebula (neb = colour) from fractal noise."""
        for y in range(H):
            base = mix(SPACE_TOP, SPACE_LOW, (y / (H - 1)) ** 1.4 * depth)
            for x in range(W):
                c = base
                if neb is not None:
                    n = fbm(x / 22.0 + drift, y / 9.0, seed)
                    n = max(0.0, (n - 0.46) / 0.54) ** 1.8
                    c = add(c, neb, n * 0.55)
                self.bg[y][x] = c

    def glow(self, cx, cy, radius, colour, power=1.0, squash=2.1):
        """A soft round light on the background, in cell units (squash: cells are about twice as tall as wide)."""
        r2 = radius * radius
        y0, y1 = max(0, int(cy - radius / squash) - 1), min(H, int(cy + radius / squash) + 2)
        x0, x1 = max(0, int(cx - radius) - 1), min(W, int(cx + radius) + 2)
        for y in range(y0, y1):
            dy = (y - cy) * squash
            for x in range(x0, x1):
                d2 = (x - cx) ** 2 + dy * dy
                if d2 < r2:
                    k = (1.0 - math.sqrt(d2) / radius) ** 2 * power
                    self.bg[y][x] = add(self.bg[y][x], colour, k)

    def put(self, x, y, glyph, colour):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            self.ch[y][x], self.fg[y][x] = glyph, colour

    def text(self, x, y, s, colour):
        for i, g in enumerate(s):
            self.put(x + i, y, g, colour)

    # the braille layer (dot coordinates: 0..SW-1, 0..SH-1)
    def dot(self, sx, sy, colour):
        sx, sy = int(round(sx)), int(round(sy))
        if 0 <= sx < SW and 0 <= sy < SH:
            self.dots[(sx, sy)] = colour

    def line(self, x0, y0, x1, y1, c0, c1=None, step=0.7):
        c1 = c0 if c1 is None else c1
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(n + 1):
            t = i / n
            self.dot(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, mix(c0, c1, t))

    def arc(self, cx, cy, r, a0, a1, colour, fade=None):
        n = max(8, int(abs(a1 - a0) * r * 1.4))
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            c = colour if fade is None else mix(colour, fade, abs(i / n - 0.5) * 2)
            self.dot(cx + math.cos(a) * r, cy + math.sin(a) * r * 0.5 * 2, c)

    def poly(self, pts, edge, light=None, fill=None, density=2):
        """A hull outline: each edge lit by its slope (edges facing up and left take the light), and a sparse
        dither inside (one dot in `density` on every other row), so a hull is drawn as a shape, not a block."""
        for i in range(len(pts)):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
            c = edge
            if light is not None:
                nx, ny = (y1 - y0), -(x1 - x0)
                k = max(0.0, (-nx * 0.5 - ny) / (math.hypot(nx, ny) or 1))
                c = mix(edge, light, k)
            self.line(x0, y0, x1, y1, c)
        if fill is not None:
            ys = [p[1] for p in pts]
            for sy in range(int(min(ys)) + 1, int(max(ys)), 2):
                xs = []
                for i in range(len(pts)):
                    (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
                    if (y0 <= sy < y1) or (y1 <= sy < y0):
                        xs.append(x0 + (sy - y0) * (x1 - x0) / (y1 - y0))
                xs.sort()
                for a, b in zip(xs[0::2], xs[1::2]):
                    for sx in range(int(a) + 2, int(b) - 1):
                        if (sx + sy // 2) % density == 0:
                            self.dot(sx, sy, fill)

    def bits(self, rows, width, ox, oy, colour_at):
        """A bitmap (hex rows) onto the braille layer at dot (ox, oy); colour_at(x, y) picks each dot's colour."""
        for y, r in enumerate(rows):
            v = int(r, 16)
            for x in range(width):
                if v >> (width - 1 - x) & 1:
                    cx, cy = int(round(ox + x)) >> 1, int(round(oy + y)) >> 2
                    if 0 <= cx < W and 0 <= cy < H:
                        self.ch[cy][cx] = ' '                       # a star does not punch a hole in a letter
                    self.dot(ox + x, oy + y, colour_at(x, y))

    # out
    def cells(self):
        """Fold the braille layer into the cells: a cell with dots shows the braille glyph, coloured by the
        brightest of its dots (a thin line keeps its colour; it is not averaged into the dark)."""
        ch = [row[:] for row in self.ch]
        fg = [row[:] for row in self.fg]
        acc = {}
        for (sx, sy), c in self.dots.items():
            cx, cy = sx >> 1, sy >> 2
            a = acc.setdefault((cx, cy), [0, c])
            a[0] |= BRAILLE[sy & 3][sx & 1]
            if sum(c) > sum(a[1]):
                a[1] = c
        for (cx, cy), (bits, c) in acc.items():
            if ch[cy][cx] == ' ':
                ch[cy][cx], fg[cy][cx] = chr(0x2800 + bits), c
        return [[(ch[y][x], hx(fg[y][x]), hx(self.bg[y][x])) for x in range(W)] for y in range(H)]


def to_ansi(cells):
    out, last = [], None
    for row in cells:
        for g, f, b in row:
            if (f, b) != last:
                fr, bg = rgb(f), rgb(b)
                out.append('\x1b[38;2;%d;%d;%dm\x1b[48;2;%d;%d;%dm' % (fr + bg))
                last = (f, b)
            out.append(g)
        out.append('\x1b[0m\n')
        last = None
    return ''.join(out)


# ---------------------------------------------------------------- shared pieces
# the name, set in a thin face at 2x4 dots a cell (made once from DejaVu Sans ExtraLight, a free font; stored as bits)
TITLE_W, TITLE_H = 220, 54                       # 0.15.8: THE MARIGOLD COMPACT, on two lines (GEM-724)
TITLE_ROWS = ['ffff8f001cfffc007e001f003e00ffe01e00fe0003f803c003ff800', 'ffff8f001cfffc007e003f003e00fff81e03ff800ffe03c003fff00', 'ffff8f001cfffc007e003f003f00fffc1e07ffc01fff03c003fff80', '01e00f001cf000007f003f007f00f03e1e0f83e03e0f83c003c07c0', '01e00f001cf000007f007f007700f00e1e1f01f07c07c3c003c03c0', '01e00f001cf000007f0077007780f00f1e1e00f07803c3c003c01e0', '01e00f001cf000007f807700e380f00f1e3c0070f001e3c003c00e0', '01e00f001cf000007b80e700e380f00f1e3c0000f001e3c003c00f0', '01e00f001cf000007bc0e701e3c0f00f1e380000e000e3c003c00f0', '01e00ffffcfff8007bc1e701e1c0f00e1e380000e000e3c003c00f0', '01e00ffffcfff80079c1c701c1c0f03e1e380000e000e3c003c0070', '01e00ffffcfff80079e1c703c1e0fffc1e380ff8e000e3c003c0070', '01e00f001cf0000078e3c703c0e0fff81e380ff8e000e3c003c00f0', '01e00f001cf0000078e38703ffe0fff01e380ff8e000e3c003c00f0', '01e00f001cf0000078f38707fff0f0781e380078f001e3c003c00f0', '01e00f001cf0000078778707fff0f0781e3c0070f001e3c003c00e0', '01e00f001cf00000787707070078f03c1e1e00707803c3c003c01e0', '01e00f001cf00000783f070f0078f03c1e1f00f07c07c3c003c03c0', '01e00f001cf00000783e070f0038f01e1e0f83e03e0f83c003c07c0', '01e00f001cfffc00783e070e003cf01e1e07ffc01fff03fff3fff80', '01e00f001cfffc00781e071e003cf00f1e03ff800ffe03fff3ffe00', '01e00f001cfffc00781c071e001cf0071e00fe0003f803fff3ff800', '0000000000000000000000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000000000', '0000000000000000000000000000000000000000000000000000000', '01fc000000fe00001f8007c003ff8000001f0000000fe00003fffe0', '07ff000003ff80001f800fc003ffe000001f0000003ff80003fffe0', '0fff800007ffc0001f800fc003fff000001f8000007ffc0003fffe0', '1f07c0000f83e0001fc00fc003c0f800003f800000f83e000007800', '3e03e0001f01f0001fc01fc003c03800003b800001f01f000007800', '3c01e0001e00f0001fc01dc003c03c00003bc00001e00f000007800', '7800e0003c0078001fe01dc003c03c000071c00003c007000007800', '780000003c0078001ee039c003c03c000071c00003c000000007800', '70000000380038001ef039c003c03c0000f1e000038000000007800', '70000000380038001ef079c003c0380000f0e000038000000007800', '70000000380038001e7071c003c0780000e0e000038000000007800', '70000000380038001e7871c003fff00001e0f000038000000007800', '70000000380038001e38f1c003ffe00001e07000038000000007800', '70000000380038001e38e1c003ff800001fff000038000000007800', '780000003c0078001e3ce1c003c0000003fff80003c000000007800', '7800e0003c0078001e1de1c003c0000003fff80003c007000007800', '3c01e0001e00f0001e1dc1c003c0000003803c0001e00f000007800', '3e03e0001f01f0001e0fc1c003c0000007803c0001f01f000007800', '1f07c0000f83e0001e0f81c003c0000007801c0000f83e000007800', '0fff800007ffc0001e0f81c003c0000007001e00007ffc000007800', '07ff000003ff80001e0781c003c000000f001e00003ff8000007800', '01fc000000fe00001e0701c003c000000f000e00000fe0000007800']


STAR_GLYPHS = ('·', '·', '∙', '•', '✧', '✦')


def starfield(fr, seed, t, speed=1.0, count=150, streak=0.0, cx=W / 2, cy=H / 2):
    """Three depths of stars drifting left; with streak > 0 they stretch into lines away from (cx, cy)."""
    for i in range(count):
        layer = i % 3
        bx, by = _hash(i, 1, seed) * W, _hash(i, 2, seed) * H
        tw = 0.6 + 0.4 * math.sin(t * (1.3 + layer) + i)
        x = (bx - t * speed * (0.25 + layer * 0.45)) % W
        bright = (0.35 + 0.3 * layer) * tw
        c = mix(SPACE_TOP, mix(ICE, rgb('#fff4dc'), _hash(i, 3, seed)), bright)
        if streak > 0:
            sx, sy = x * 2, by * 4
            dx, dy = sx - cx * 2, sy - cy * 4
            d = math.hypot(dx, dy) or 1
            ln = streak * (0.3 + layer * 0.45) * (d / 40.0) ** 1.2 * 6
            if layer == 0 and i % 2:
                continue
            fr.line(sx, sy, sx + dx / d * ln, sy + dy / d * ln, mix(SPACE_TOP, c, 0.25), c, step=0.9)
        else:
            g = STAR_GLYPHS[min(5, int(bright * 5.5 + _hash(i, 4, seed) * 1.2))] if layer == 2 else STAR_GLYPHS[0 if bright < 0.5 else 2]
            fr.put(x, by, g, c)


def ship_shape(cx, cy, scale=1.0, flip=False):
    """Our own courier hull in dot coordinates: a long needle nose, a swept wing, two engine pods. Not any real ship."""
    pts = [(-30, 0), (-8, -3), (2, -5), (12, -14), (16, -14), (12, -5), (22, -4), (24, -2), (24, 2), (22, 4), (12, 5),
           (16, 12), (12, 12), (2, 5), (-8, 3)]
    s = -1 if flip else 1
    return [(cx + x * scale * s, cy + y * scale) for x, y in pts]


def line_shape(cx, cy, scale=1.0, flip=False):
    """A ship of the line, our own: long, blunt-nosed, a dorsal tower and a keel, broad at the drive."""
    pts = [(-30, -1), (-26, -4), (-6, -5), (-2, -10), (6, -10), (8, -5), (24, -6), (26, -3), (26, 3), (24, 6), (6, 6),
           (2, 9), (-4, 9), (-6, 5), (-26, 4), (-30, 1)]
    s = -1 if flip else 1
    return [(cx + x * scale * s, cy + y * scale) for x, y in pts]


def draw_ship(fr, cx, cy, scale=1.0, burn=1.0, t=0.0, flip=False, lamp=True, kind='courier', hull=None):
    s = -1 if flip else 1
    shape = line_shape if kind == 'line' else ship_shape
    lit = HULL_LIT if hull is None else hull
    fr.poly(shape(cx, cy, scale, flip), HULL_DARK, light=lit, fill=mix(rgb('#5b6680'), lit, 0.15), density=3)
    fr.line(cx - 20 * scale * s, cy - 0.5, cx + 18 * scale * s, cy - 0.5, rgb('#aab6cc'))       # the spine line
    # cockpit glint and running lights
    fr.dot(cx - 9 * scale * s, cy - 2 * scale, CYAN)
    if lamp and int(t * 3) % 2 == 0:
        fr.dot(cx + 14 * scale * s, cy - 13 * scale, RED)
        fr.dot(cx + 14 * scale * s, cy + 11 * scale, rgb('#4cff8a'))
    # the drive: a glow on the background and a thin plume of dots
    if burn > 0:
        ex = cx + 25 * scale * s
        if scale >= 0.7:
            fr.glow(ex / 2, cy / 4, 6 * burn * scale, rgb('#3aa8ff'), 0.55)
            fr.glow(ex / 2, cy / 4, 2.5 * burn * scale, rgb('#bfe8ff'), 0.6)
        for k in range(int(26 * burn)):
            px = ex + s * (k * 1.7 + _hash(k, int(t * 20), 9) * 3)
            py = cy + (_hash(k, int(t * 20), 8) - 0.5) * (2 + k * 0.25)
            fr.dot(px, py, mix(rgb('#e8f7ff'), rgb('#1e4fa8'), k / (26 * burn)))


def planet(fr, cx, cy, r, body, rim, t=0.0, seed=4, squash=2.1):
    """A planet's limb in cell units. The body is shaded on the background with each edge cell blended by how much
    of it the disc covers (four samples a cell), so the limb is smooth, not stepped; cloud bands from noise; the light
    from the upper left falling off to the terminator; a thin bright atmosphere line on the braille layer exactly on
    the limb, and a faint haze outside it. Stars inside the disc are put out."""
    for y in range(H):
        for x in range(W):
            cov = 0
            for ox, oy in ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)):
                if math.hypot(x + ox - cx, (y + oy - cy) * squash) < r:
                    cov += 1
            dx, dy = (x + 0.5 - cx), (y + 0.5 - cy) * squash
            d = math.hypot(dx, dy)
            if cov:
                n = fbm(x / 16.0 + t * 0.03, y / 2.2, seed, 4)
                light = max(0.0, min(1.0, 0.9 - (dx / r) * 0.75 - (dy / r) * 0.45))
                c = mix(rgb('#010205'), mix(mix(body, rgb('#0d1f2e'), 0.35), add(body, rgb('#ffffff'), 0.18), n), light ** 1.2)
                c = mix(c, rim, max(0.0, (d / r - 0.93) * 10) * light * 0.45)
                fr.bg[y][x] = mix(fr.bg[y][x], c, cov / 4.0)
                if cov == 4:
                    fr.ch[y][x] = ' '
            elif d < r + 5:
                fr.bg[y][x] = add(fr.bg[y][x], rim, (1 - (d - r) / 5) ** 3 * 0.28)
    rx, ry = r * 2, r * 4 / squash
    n = int(rx * 3)
    for i in range(n + 1):
        a = math.pi + math.pi * i / n
        x, y = cx * 2 + math.cos(a) * rx, cy * 4 + math.sin(a) * ry
        lit = max(0.0, min(1.0, 0.95 - math.cos(a) * 0.8))
        fr.dot(x, y, mix(mix(rim, rgb('#020a14'), 0.5), mix(rim, rgb('#ffffff'), 0.5), lit))


def caption(fr, text, t, start=0.6, cps=38.0, colour=GOLD):
    """A caption typed at the foot of the frame, under a thin rule, wrapped to the width."""
    if not text:
        return
    shown = text[:max(0, int((t - start) * cps))]
    words, lines, cur = shown.split(' '), [], ''
    for wd in words:
        if len(cur) + len(wd) + 1 > W - 16:
            lines.append(cur)
            cur = wd
        else:
            cur = (cur + ' ' + wd).strip()
    lines.append(cur)
    top = H - 2 - len(lines)
    for y in range(top - 1, H):
        for x in range(W):
            fr.bg[y][x] = mix(fr.bg[y][x], rgb('#020308'), 0.55)
            if fr.ch[y][x] != ' ' and y >= top:
                fr.ch[y][x] = ' '
    for x in range(8, W - 8):
        k = 1 - abs(x - W / 2) / (W / 2 - 8)
        fr.put(x, top - 1, '─', mix(rgb('#0a0f22'), mix(STEEL, colour, 0.3), k ** 0.6))
    for i, ln in enumerate(lines):
        fr.text(8, top + i, ln, colour)
    if int(t * 2.5) % 2 == 0 and len(shown) < len(text):
        fr.put(8 + len(lines[-1]), top + len(lines) - 1, '▏', colour)
    for k in list(fr.dots):
        if k[1] >= (top - 1) * 4:
            del fr.dots[k]


def fade(cells, k):
    """k=1 full, 0 black (used for the open and the close of each scene)."""
    if k >= 1:
        return cells
    blk = (2, 3, 8)
    return [[(g, hx(mix(blk, rgb(f), k)), hx(mix(blk, rgb(b), k))) for g, f, b in row] for row in cells]


# ---------------------------------------------------------------- the scenes
def sc_title(t, ship=''):
    fr = Frame()
    fr.space(seed=3, neb=rgb('#3b1f6b'), drift=t * 0.03)
    fr.glow(W * 0.5, H * 0.42, 52, rgb('#16264a'), 0.9)
    starfield(fr, 11, t, speed=0.6)
    ROWS, TW, TH = TITLE_ROWS, TITLE_W, TITLE_H
    ox, oy = (SW - TW) // 2, int(SH * 0.40) - TH // 2
    sweep = (t * 70) % (TW + 120) - 60
    def col(x, y):
        base = mix(rgb('#c9d6ee'), GOLD, y / TH)
        return mix(base, rgb('#ffffff'), max(0.0, 1 - abs(x - sweep) / 14.0))
    fr.bits(ROWS, TW, ox, oy, col)
    # a fine horizon line under the name, and a lens flare that rides the sweep
    for sx in range(ox - 20, ox + TW + 20):
        k = 1 - abs(sx - SW / 2) / (TW / 2 + 20)
        if k > 0:
            fr.dot(sx, oy + TH + 6, mix(rgb('#0b1430'), ICE, k ** 1.5))
    fx = (ox + min(max(sweep, 0), TW)) / 2.0
    fr.glow(fx, (oy + TH / 2) / 4.0, 10, rgb('#8fb8ff'), 0.45)
    if t > 1.2:
        k = min(1.0, (t - 1.2) / 1.2)
        fr.text(W // 2 - 10, (oy + TH) // 4 + 3, 'A Space Trading Game', mix(SPACE_LOW, GOLD, k))
        fr.text(W // 2 - 20, (oy + TH) // 4 + 5, 'a merchant  ·  the Tailings  ·  the Long', mix(SPACE_LOW, STEEL, k))
    return fr


def sc_lift(t, ship='Marigold'):
    fr = Frame()
    fr.space(seed=7, neb=rgb('#123a5c'), drift=t * 0.01)
    starfield(fr, 21, t, speed=0.3, count=120)
    planet(fr, W * 0.30, H * 1.62, 78, rgb('#2f6f8f'), rgb('#7fd4ff'), t)
    # the ship climbs off the limb toward the upper right, burning
    p = min(1.0, t / 6.0)
    e = p * p * (3 - 2 * p)
    cx, cy = SW * (0.30 + 0.38 * e), SH * (0.70 - 0.40 * e)
    draw_ship(fr, cx, cy, scale=1.0 + 0.25 * e, burn=0.6 + 0.6 * e, t=t, flip=True)
    caption(fr, '%s lifts from Anchorhold.' % ship, t, start=1.5)
    return fr


def sc_long(t, ship=''):
    fr = Frame()
    fr.space(seed=5, neb=rgb('#1a2b6b'), drift=t * 0.2, depth=0.6)
    s = min(1.0, t / 2.2)
    streak = 0.0 if t < 0.6 else min(9.0, (t - 0.6) ** 2 * 2.6)
    starfield(fr, 31, t, speed=0.4 + s * 3, count=170, streak=streak, cx=W * 0.62, cy=H * 0.46)
    fr.glow(W * 0.62, H * 0.46, 30 + streak * 3, rgb('#2b56c9'), 0.22 * s)
    if t > 2.4:
        fr.glow(W * 0.62, H * 0.46, 11, rgb('#dff3ff'), min(0.5, (t - 2.4) * 0.4))
    draw_ship(fr, SW * 0.30, SH * 0.48, scale=1.15, burn=1.0 + s * 0.5, t=t, flip=True, lamp=False)
    caption(fr, 'The stars smear. You are in the Long, and they are not.', t, start=2.2)
    return fr


def sc_boat(t, ship=''):
    fr = Frame()
    fr.space(seed=9, neb=rgb('#3a1424'), drift=t * 0.01, depth=0.8)
    starfield(fr, 41, t, speed=0.15, count=110)
    # far off: a small boat, tumbling slowly, its beacon pulsing amber
    bx, by = SW * 0.68, SH * 0.34
    a = t * 0.3
    pts = [(-16, -5), (6, -7), (14, -3), (16, 0), (14, 3), (6, 7), (-16, 5), (-20, 0)]
    pts = [(bx + x * math.cos(a) - y * math.sin(a), by + (x * math.sin(a) + y * math.cos(a)) * 0.9) for x, y in pts]
    fr.poly(pts, rgb('#3a4052'), light=rgb('#d6dceb'), fill=rgb('#454c60'), density=3)
    hx_, hy_ = bx + 10 * math.cos(a), by + 10 * math.sin(a) * 0.9
    fr.line(hx_, hy_, hx_ + 3, hy_ - 8, rgb('#8a90a0'))                  # the beacon mast
    pulse = max(0.0, math.sin(t * 2.6)) ** 3
    fr.glow((hx_ + 3) / 2, (hy_ - 8) / 4, 2 + 6 * pulse, AMBER, 0.25 + 0.6 * pulse)
    fr.dot(hx_ + 3, hy_ - 9, mix(rgb('#6a4a1a'), AMBER, 0.3 + 0.7 * pulse))
    for k in range(3):                                                     # rings of the call going out
        rr = ((t * 14 + k * 18) % 54)
        if rr > 4:
            fr.arc(hx_ + 3, hy_ - 9, rr, -2.4, -0.7, mix(AMBER, SPACE_TOP, rr / 54))
    # the comms board: a thin frame, a carrier, the voice riding it
    x0, x1, yt, yb = 8, 64, 20, 28
    fr.text(x0, yt, '┌' + '─' * (x1 - x0 - 1) + '┐', rgb('#2a4a3c'))
    fr.text(x0, yb, '└' + '─' * (x1 - x0 - 1) + '┘', rgb('#2a4a3c'))
    for y in range(yt + 1, yb):
        fr.put(x0, y, '│', rgb('#2a4a3c'))
        fr.put(x1, y, '│', rgb('#2a4a3c'))
        for x in range(x0 + 1, x1):
            fr.bg[y][x] = mix(fr.bg[y][x], rgb('#06140f'), 0.7)
    oy, wd = (yt + yb) / 2.0 * 4 + 2, (x1 - x0 - 2) * 2
    for i in range(wd):
        ph = i * 0.23 - t * 7
        env = (0.25 + 0.75 * abs(math.sin(i * 0.031 - t * 1.7))) * (0.6 + 0.4 * pulse)
        y = oy + (math.sin(ph) * 0.8 + math.sin(ph * 2.3 + 1) * 0.35) * 11 * env
        fr.dot((x0 + 1) * 2 + i, y, mix(rgb('#2f6a50'), rgb('#7dffbf'), env))
        if i % 3 == 0:
            fr.dot((x0 + 1) * 2 + i, oy, rgb('#163a2c'))
    on = int(t * 2) % 2 == 0
    fr.text(x0 + 2, yt, ' DISTRESS · OLD BAND ', rgb('#ff6b6b') if on else rgb('#7a3a3a'))
    fr.text(x1 - 12, yb, ' %05.1f s ' % (t * 1.0 + 212.4), rgb('#4f8a70'))
    caption(fr, 'You come out of the Long into a quiet system and the comms board is lit before the drive has stopped ticking.', t, start=1.0, cps=46)
    return fr


def sc_starfall(t, ship=''):
    """No caption: act III's words are Shakespeare's and are not built yet. Two fleets come out of the Long at once."""
    fr = Frame()
    fr.space(seed=13, neb=rgb('#4a2a12'), drift=t * 0.02)
    starfield(fr, 51, t, speed=0.2, count=130)
    for i in range(20):
        side = i % 2
        k = i // 2
        when = 0.4 + _hash(i, 7, 13) * 3.6
        if t < when:
            continue
        age = t - when
        lane = k % 5
        col = k // 5
        x = (SW * (0.10 + 0.13 * col + 0.04 * _hash(i, 5, 13))) if side == 0 else (SW * (0.90 - 0.13 * col - 0.04 * _hash(i, 6, 13)))
        y = SH * (0.14 + 0.15 * lane) + (_hash(i, 8, 13) - 0.5) * 8 + (6 if col % 2 else 0)
        sc = 0.42 + 0.12 * _hash(i, 9, 13)
        if age < 0.7:                                   # the flash of arrival: a ring that opens and fades
            r = 3 + age * 26
            fr.arc(x, y, r, 0, math.pi * 2, mix(rgb('#fff1d6'), rgb('#3a2410'), age / 0.7))
        hue = rgb('#d9e2f2') if side == 0 else rgb('#f2dcc4')
        draw_ship(fr, x, y, scale=sc, burn=0.3, t=t + i, flip=(side == 0), lamp=True, kind='courier' if side == 0 else 'line', hull=hue)
        if side == 1 and 1.2 < age and 4.6 > t and int((t * 7 + i * 3)) % 9 == 0:          # a shot across the gap
            tx = SW * 0.25 + _hash(i, int(t * 3), 3) * SW * 0.15
            fr.line(x - 16 * sc, y, tx, y + (_hash(i, int(t * 3), 4) - 0.5) * 24, rgb('#ffb070'), rgb('#40200a'), step=0.9)
    if t > 4.6:                                         # the second minute: they see where they are, and stop
        k = min(1.0, (t - 4.6) / 0.8)
        fr.glow(W / 2, H * 0.5, 30, rgb('#2a1a0c'), 0.4 * k)
    if t > 5.4:
        k = min(1.0, (t - 5.4) / 1.0)
        fr.text(W // 2 - 7, 1, 'S T A R F A L L', mix(SPACE_TOP, GOLD, k))
    return fr


SCENES = {
    'title': (sc_title, 7.0, 'The title.'),
    'lift': (sc_lift, 7.0, 'Leaving Anchorhold: a planet\'s limb, the ship climbing on its drive.'),
    'long': (sc_long, 6.0, 'Into the Long: the stars stretch into lines and the light folds in.'),
    'boat': (sc_boat, 8.0, 'Act I\'s hook: a quiet system, a tumbling boat, the distress trace on the board.'),
    'starfall': (sc_starfall, 7.0, 'Act III: two fleets come out of the Long at once.'),
}


def scene(name, fps=12, ship='Marigold'):
    fn, secs, about = SCENES[name]
    n = int(secs * fps)
    frames = []
    for i in range(n):
        t = i / float(fps)
        k = min(1.0, t / 0.6, (secs - t) / 0.5)
        frames.append(fade(fn(t, ship).cells(), k))
    return frames, fps, about


def main(argv):
    if len(argv) < 2 or argv[1] == 'list':
        for k, v in SCENES.items():
            print('%-9s %4.1fs  %s' % (k, v[1], v[2]))
        return
    if argv[1] == 'frame':
        fn = SCENES[argv[2]][0]
        sys.stdout.write(to_ansi(fn(int(argv[3]) / 12.0).cells()))
        return
    if argv[1] == 'play':
        import time
        fps = int(argv[3]) if len(argv) > 3 else 12
        frames, fps, _ = scene(argv[2], fps)
        if sys.platform == 'win32':
            import os
            os.system('')                       # turns on ANSI in a Windows console
        sys.stdout.write('\x1b[?25l\x1b[2J')
        try:
            for f in frames:
                t0 = time.time()
                sys.stdout.write('\x1b[H' + to_ansi(f))
                sys.stdout.flush()
                time.sleep(max(0.0, 1.0 / fps - (time.time() - t0)))
        finally:
            sys.stdout.write('\x1b[0m\x1b[?25h\n')


if __name__ == '__main__':
    main(sys.argv)

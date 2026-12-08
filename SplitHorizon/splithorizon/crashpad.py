"""crashpad.py - where you sleep, drawn (Doc, SH2-21; owner 2026-12-01 23:27 for Ashfall: "A graphical camp setting when they
take a long rest ... also need a short rest screen", then 2026-12-02 00:48 for SH2: "They both need the full treatment").

The 'While you slept' card opens on a picture of your crash pad at night: a low room, the window with the city's towers
and their lit windows behind the rain, a neon sign outside in your best faction's colour flickering, a mattress, and the
deck on its crate with its lights blinking. Pixel by pixel in the old way (a small picture scaled up with hard edges);
rows() is pure and the same seed always gives the same room. animate() runs the rain and the lights for a few seconds."""
import random
import zlib

W, H = 120, 36
NEON = {'aurelian': '#28E0FF', 'brightwater': '#7DFF8A', 'halvorsen': '#FFD34D', 'corvid': '#FF8A3D', 'tessellate': '#B47CFF',
        'washline': '#43E3FF', 'commons': '#FF2BD6', 'authority': '#FF4D4D'}


def rows(seed, neon='#FF2BD6'):
    """The room as H rows of W colours."""
    r = random.Random(zlib.crc32(str(seed).encode('utf-8')))
    wall, wall2, floor = '#15121C', '#1C1826', '#0E0C12'
    px = [[wall if (x // 9 + y // 6) % 2 else wall2 for x in range(W)] for y in range(H)]

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            px[y][x] = c

    def box(x0, y0, x1, y1, c):
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                put(xx, yy, c)
    box(0, 27, W - 1, H - 1, floor)                                  # the floor, boards
    for x in range(0, W, 7):
        for y in range(28, H):
            put(x, y, '#08070B')
    wx0, wy0, wx1, wy1 = 46, 3, 104, 22                              # the window, and the city through it
    box(wx0, wy0, wx1, wy1, '#070A14')
    for k in range(9):
        tx = wx0 + 2 + k * 6 + r.randrange(0, 3)
        th = r.randrange(6, 17)
        box(tx, wy1 - th, tx + 4, wy1, '#0F1424')
        for yy in range(wy1 - th + 1, wy1, 2):
            for xx in (tx + 1, tx + 3):
                if r.random() < 0.45:
                    put(xx, yy, r.choice(('#FFC56A', '#43E3FF', '#FFE9A8')))
    box(wx0 - 1, wy0 - 1, wx1 + 1, wy0 - 1, '#3A3446')              # the frame and its cross bars
    box(wx0 - 1, wy1 + 1, wx1 + 1, wy1 + 2, '#3A3446')
    box(wx0 - 1, wy0, wx0 - 1, wy1, '#3A3446')
    box(wx1 + 1, wy0, wx1 + 1, wy1, '#3A3446')
    box((wx0 + wx1) // 2, wy0, (wx0 + wx1) // 2, wy1, '#3A3446')
    for i, ch in enumerate('OPEN 24'):                               # the sign outside, its colour your city's
        put(wx1 - 16 + i * 2, wy0 + 3, neon)
    box(4, 23, 36, 27, '#3A2E3E')                                    # the mattress, the sleeper under a blanket
    box(4, 21, 36, 23, '#58486A')
    box(6, 19, 11, 22, '#D9C9B9')                                    # the pillow
    box(8, 19, 11, 21, '#C89A78')                                    # a head on it
    box(8, 18, 11, 18, '#2A1E1A')
    box(108, 21, 118, 27, '#3B2F22')                                 # a crate, the deck on it
    box(108, 21, 118, 21, '#5A4734')
    box(109, 18, 117, 20, '#22262C')
    box(110, 17, 116, 17, '#3A4048')
    return px


def photo(tk, seed, neon, zoom):
    img = tk.PhotoImage(width=W, height=H)
    img.put(' '.join('{' + ' '.join(row) + '}' for row in rows(seed, neon)))
    return img.zoom(zoom, zoom)


def animate(cv, root, zoom, neon, seconds=8):
    """Rain down the window, the sign flickering, the deck's lights; stops itself (and when the canvas goes)."""
    r = random.Random()
    wx0, wy0, wx1, wy1 = 46 * zoom, 3 * zoom, 104 * zoom, 22 * zoom
    drops = [[r.uniform(wx0, wx1), r.uniform(wy0, wy1), r.uniform(3, 7)] for _ in range(26)]
    steps = int(seconds * 1000 / 70)

    def frame(k):
        try:
            if not cv.winfo_exists():
                return
        except Exception:
            return
        cv.delete('fx')
        for d in drops:
            d[1] += d[2]
            if d[1] > wy1:
                d[0], d[1] = r.uniform(wx0, wx1), wy0
            cv.create_line(d[0], d[1], d[0] - 1, d[1] + 5, fill='#6C82A8', tags='fx')
        if (k // 3) % 7 != 0:                                       # the sign stutters
            cv.create_rectangle((wx1 - 17 * zoom), wy0 + 2 * zoom, wx1 - 2 * zoom, wy0 + 5 * zoom, outline=neon, tags='fx')
        for i in range(3):
            on = (k + i * 3) % 8 < 4
            cv.create_rectangle((110 + i * 2) * zoom, 19 * zoom, (111 + i * 2) * zoom - 1, 20 * zoom - 1,
                                fill=('#3BFF6A', '#FFB000', '#FF4040')[i] if on else '#1A1C20', outline='', tags='fx')
        if k < steps:
            root.after(70, lambda: frame(k + 1))
    frame(0)

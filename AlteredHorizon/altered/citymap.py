"""citymap.py - the city as a picture (Dexter, 12-07, work paths block 3): a night map of a generated city, its
districts as lit blocks and its routes as transit lines, drawn from city.generate() alone. Same seed, same picture.

  layout(city, w, h)        -> {district id: (x, y)}   (pure; a spring layout seeded by the city's seed)
  ops(city, w, h, here, t)  -> a list of draw rows (pure; a test can read it):
        ('rect', x0, y0, x1, y1, fill) ('line', x0, y0, x1, y1, fill, width) ('poly', [x, y, ...], fill)
        ('oval', x0, y0, x1, y1, fill, outline) ('text', x, y, words, fill, size, anchor, bold)
  draw(canvas, city, here=0, t=0.0, tag='city')         the Tk side: plays ops() onto a tk.Canvas
  tile_ops(kind, x, y, s, colour, seed, t)               one district tile (the skyline for 'Reach', 'Stack', ...)
The tiles are keyed by the district name's SECOND word (city.SECOND), the ring colour by its power (city.POWERS).
Words on the map are the game's own: the district's name, its power, its mood. No PIL; nothing loaded from disk."""
import math
import random

from . import city as _city

BG, STREET, WATER = '#070a14', '#111a2c', '#0b2238'
POWER_COLOUR = dict(zip(_city.POWERS, ['#6fd3ff', '#ffb04a', '#ff5fa8', '#7dffb0', '#ffe066', '#c08bff', '#d9c6a0', '#5fe0d8']))
DANGER = ['#3a4a5a', '#7dffb0', '#c8e86a', '#ffd24a', '#ff8a3a', '#ff4a4a']


def _mix(a, b, t):
    va, vb = [int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(va[i] + (vb[i] - va[i]) * t) for i in range(3))


def layout(city, w=720, h=420):
    ds = city['Districts']; n = len(ds)
    r = random.Random('map|%s' % city['Seed'])
    pos = [[math.cos(i * 6.283 / n) + r.uniform(-.2, .2), math.sin(i * 6.283 / n) + r.uniform(-.2, .2)] for i in range(n)]
    for _ in range(300):                                      # springs along routes, every pair pushes apart
        f = [[0.0, 0.0] for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                dx, dy = pos[i][0] - pos[j][0], pos[i][1] - pos[j][1]
                d = max(0.05, math.hypot(dx, dy))
                k = 0.02 / (d * d)
                if j in ds[i]['Links']:
                    k -= 0.06 * (d - 0.9)
                f[i][0] += dx / d * k; f[i][1] += dy / d * k; f[j][0] -= dx / d * k; f[j][1] -= dy / d * k
        for i in range(n):
            pos[i][0] += max(-.1, min(.1, f[i][0])); pos[i][1] += max(-.1, min(.1, f[i][1]))
    xs, ys = [p[0] for p in pos], [p[1] for p in pos]
    mx, my, top = 86, 62, 46
    pts = [[mx + (x - min(xs)) / (max(xs) - min(xs) or 1) * (w - 2 * mx),
            top + my + (y - min(ys)) / (max(ys) - min(ys) or 1) * (h - top - 2 * my - 10)] for x, y in pos]
    # no two districts on top of each other: each takes the nearest free cell of a 5 x 3 grid, nudged a little
    cols, rows = 5, 3
    cw, ch = (w - 60) / cols, (h - top - 76) / rows
    cells = [(30 + cw * (cx + .5), top + 34 + ch * (cy + .5)) for cy in range(rows) for cx in range(cols)]
    free = list(range(len(cells)))
    for i in sorted(range(n), key=lambda i: -len(ds[i]['Links'])):
        k = min(free, key=lambda c: (cells[c][0] - pts[i][0]) ** 2 + (cells[c][1] - pts[i][1]) ** 2)
        free.remove(k)
        pts[i] = [cells[k][0] + r.uniform(-8, 8), cells[k][1] + r.uniform(-6, 6)]
    return {ds[i]['Id']: (int(p[0]), int(p[1])) for i, p in enumerate(pts)}


def tile_ops(kind, x, y, s, colour, seed=0, t=0.0):
    """A district tile about 2s wide and 1.4s tall, centred on (x, y) with its ground at y + 0.5 s. Buildings are dark
    slabs with windows in the power's colour; each kind has its own skyline."""
    r = random.Random('tile|%s|%s' % (kind, seed))
    o = []
    dark, mid = _mix(BG, colour, 0.28), _mix(BG, colour, 0.5)
    g = y + s * 0.5

    def slab(cx, w, hh, c=dark, lit=0.5):
        x0, x1, y0 = cx - w / 2, cx + w / 2, g - hh
        o.append(('rect', x0, y0, x1, g, c))
        o.append(('line', x0, y0, x0, g, _mix(c, colour, 0.5), 1))
        wy = y0 + 3
        while wy < g - 3:
            wx = x0 + 2
            while wx < x1 - 2:
                if r.random() < lit:
                    on = r.random() > 0.08 or int(t * 2 + wx) % 5
                    o.append(('rect', wx, wy, wx + 2, wy + 2, colour if on else mid))
                wx += 4
            wy += 5

    if kind == 'Spire':
        slab(x - s * .5, s * .3, s * .5); slab(x + s * .5, s * .34, s * .6)
        o.append(('poly', [x - s * .16, g, x - s * .1, g - s * 1.0, x, g - s * 1.5, x + s * .1, g - s * 1.0, x + s * .16, g], mid))
        o.append(('line', x, g - s * 1.5, x, g - s * 1.75, colour, 1))
        o.append(('oval', x - 2, g - s * 1.75 - 2, x + 2, g - s * 1.75 + 2, '#ff4a4a' if int(t * 2) % 2 else dark, ''))
    elif kind == 'Stack':
        for i in range(5):
            slab(x - s * .7 + i * s * .35, s * .32, s * (0.7 + 0.5 * r.random()), lit=0.7)
    elif kind == 'Heights':
        for i, hh in enumerate((.5, .8, 1.15, .9, .6)):
            slab(x - s * .7 + i * s * .35, s * .3, s * hh)
        o.append(('line', x - s, g - s * .2, x + s, g - s * .5, mid, 1))
    elif kind == 'Sprawl':
        for i in range(9):
            slab(x - s * .9 + i * s * .225, s * .2, s * (0.18 + 0.25 * r.random()), lit=0.35)
    elif kind == 'Grid':
        for i in range(4):
            slab(x - s * .66 + i * s * .44, s * .36, s * .62, lit=0.8)
        o.append(('line', x - s, g - s * .66, x + s, g - s * .66, colour, 1))
    elif kind == 'Market':
        for i in range(5):                                    # awnings and lanterns
            cx = x - s * .8 + i * s * .4
            o.append(('poly', [cx - s * .2, g - s * .3, cx, g - s * .5, cx + s * .2, g - s * .3], _mix(mid, colour, 0.3 * (i % 2))))
            o.append(('rect', cx - s * .16, g - s * .3, cx + s * .16, g, dark))
            o.append(('oval', cx - 2, g - s * .62, cx + 2, g - s * .62 + 4, colour if (int(t * 3) + i) % 4 else mid, ''))
        slab(x + s * .1, s * .3, s * .9)
    elif kind == 'Yards':
        o.append(('line', x - s, g - s * .7, x + s * .6, g - s * .7, mid, 2))                 # a gantry
        for cx in (x - s * .9, x + s * .5):
            o.append(('line', cx, g, cx, g - s * .7, mid, 2))
        for i in range(6):                                    # stacked boxes
            o.append(('rect', x - s * .7 + (i % 3) * s * .36, g - s * .16 * (1 + i // 3), x - s * .7 + (i % 3) * s * .36 + s * .32, g - s * .16 * (i // 3) - 1,
                      _mix(dark, ('#ffb04a', '#6fd3ff', '#ff5fa8')[i % 3], 0.45)))
        slab(x + s * .8, s * .24, s * .5)
    elif kind == 'Harbor':
        o.append(('rect', x - s, g - 2, x + s, g + s * .22, WATER))
        for i in range(3):
            o.append(('line', x - s * .8 + i * s * .5, g + 4 + i * 3, x - s * .5 + i * s * .5, g + 4 + i * 3, _mix(WATER, colour, 0.5), 1))
        o.append(('poly', [x - s * .7, g, x - s * .6, g - s * .16, x - s * .1, g - s * .16, x, g], mid))            # a hull
        o.append(('line', x - s * .4, g - s * .16, x - s * .4, g - s * .6, mid, 1))
        o.append(('line', x + s * .3, g, x + s * .3, g - s * .9, mid, 2)); o.append(('line', x + s * .3, g - s * .9, x + s * .9, g - s * .7, mid, 2))   # a crane
        slab(x + s * .75, s * .3, s * .5)
    elif kind == 'Basin':
        o.append(('oval', x - s, g - s * .2, x + s, g + s * .3, WATER, ''))
        for i in range(4):
            slab(x - s * .75 + i * s * .5, s * .26, s * (0.35 + 0.3 * r.random()))
        o.append(('line', x - s * .7, g + s * .1, x + s * .7, g + s * .1, _mix(WATER, colour, 0.6), 1))
    else:                                                     # Reach: a long low line running out to a mast
        for i in range(6):
            slab(x - s * .85 + i * s * .3, s * .26, s * (0.55 - i * 0.07))
        o.append(('line', x + s * .85, g, x + s * .85, g - s * 1.0, mid, 1))
        o.append(('oval', x + s * .85 - 2, g - s - 2, x + s * .85 + 2, g - s + 2, colour if int(t * 2) % 2 else mid, ''))
    return o


def ops(city, w=720, h=420, here=0, t=0.0):
    r = random.Random('bg|%s' % city['Seed'])
    pos = layout(city, w, h)
    o = [('rect', 0, 0, w, h, BG)]
    # the ground: a faint street grid, and a river that is the same for a seed
    for gx in range(0, w, 24):
        o.append(('line', gx, 40, gx, h, STREET, 1))
    for gy in range(40, h, 24):
        o.append(('line', 0, gy, w, gy, STREET, 1))
    a, b, c = r.uniform(.2, .8) * h, r.uniform(20, 60), r.uniform(0, 6.283)
    pts = []
    for x in range(-10, w + 20, 20):
        pts += [x, a + b * math.sin(x / 130.0 + c) + 12 * math.sin(x / 37.0 + c * 2)]
    for wd, col in ((30, WATER), (2, _mix(WATER, '#6fd3ff', 0.35))):
        for i in range(0, len(pts) - 2, 2):
            o.append(('line', pts[i], pts[i + 1], pts[i + 2], pts[i + 3], col, wd))
    # the title bar
    o.append(('rect', 0, 0, w, 36, '#0c1222')); o.append(('line', 0, 36, w, 36, '#6fd3ff', 1))
    o.append(('text', 14, 18, city['Name'].upper(), '#e8f4ff', 15, 'w', True))
    o.append(('text', w - 14, 18, 'seed %s   %d districts' % (city['Seed'], len(city['Districts'])), '#6f86a8', 9, 'e', False))
    # routes: transit lines with one elbow, in the colour between the two powers; a pulse runs along the lit ones
    done = set()
    for d in city['Districts']:
        for j in d['Links']:
            k = (min(d['Id'], j), max(d['Id'], j))
            if k in done:
                continue
            done.add(k)
            (x0, y0), (x1, y1) = pos[k[0]], pos[k[1]]
            col = _mix(POWER_COLOUR[city['Districts'][k[0]]['Power']], POWER_COLOUR[city['Districts'][k[1]]['Power']], 0.5)
            near = here in k
            col2 = col if near else _mix(BG, col, 0.45)
            ex, ey = (x1, y0) if (k[0] + k[1]) % 2 else (x0, y1)
            for (ax, ay, bx, by) in ((x0, y0, ex, ey), (ex, ey, x1, y1)):
                o.append(('line', ax, ay, bx, by, _mix(BG, col2, 0.35), 5)); o.append(('line', ax, ay, bx, by, col2, 2))
            if near:
                u = (t * 0.35 + k[0] * 0.37) % 1.0
                L1 = abs(ex - x0) + abs(ey - y0); L2 = abs(x1 - ex) + abs(y1 - ey); s = u * (L1 + L2)
                px, py = (x0 + (ex - x0) * s / L1, y0 + (ey - y0) * s / L1) if (s < L1 and L1) else (ex + (x1 - ex) * (s - L1) / (L2 or 1), ey + (y1 - ey) * (s - L1) / (L2 or 1))
                o.append(('oval', px - 3, py - 3, px + 3, py + 3, '#ffffff', ''))
    # districts: the tile, a ring in the power's colour, the name, the power, the mood, danger pips
    for d in city['Districts']:
        x, y = pos[d['Id']]
        col = POWER_COLOUR[d['Power']]
        s = 26
        o.append(('oval', x - 46, y - 30, x + 46, y + 30, _mix(BG, col, 0.10), _mix(BG, col, 0.9 if d['Id'] == here else 0.4)))
        o += tile_ops(d['Name'].split()[-1], x, y - 4, s, col, d['Id'], t)
        o.append(('text', x, y + 24, d['Name'], '#e8f4ff' if d['Id'] == here else '#b8c6dc', 9, 'n', True))
        o.append(('text', x, y + 37, d['Power'], col, 7, 'n', False))
        o.append(('text', x, y + 47, d['Mood'], '#7f8fa8', 7, 'n', False))
        for i in range(5):
            o.append(('rect', x - 14 + i * 6, y - 40, x - 10 + i * 6, y - 36, DANGER[d['Danger']] if i < d['Danger'] else '#1a2436'))
        if d['Id'] == here:                                   # you are here: a marker that breathes
            k = 0.5 + 0.5 * math.sin(t * 4)
            o.append(('oval', x - 52 - 3 * k, y - 36 - 3 * k, x + 52 + 3 * k, y + 36 + 3 * k, '', '#ffffff'))
    # the key
    o.append(('text', 14, h - 10, 'pips: danger 1 to 5     ring and words: who runs it     lit lines: where you can go from here', '#56688a', 7, 'w', False))
    return o


def draw(canvas, city, here=0, t=0.0, tag='city', w=None, h=None, font='Consolas'):
    w, h = w or int(canvas['width']), h or int(canvas['height'])
    canvas.delete(tag)
    for row in ops(city, w, h, here, t):
        k = row[0]
        if k == 'rect':
            canvas.create_rectangle(row[1], row[2], row[3], row[4], fill=row[5], outline='', tags=tag)
        elif k == 'line':
            canvas.create_line(row[1], row[2], row[3], row[4], fill=row[5], width=row[6], tags=tag)
        elif k == 'poly':
            canvas.create_polygon(*row[1], fill=row[2], outline='', tags=tag)
        elif k == 'oval':
            canvas.create_oval(row[1], row[2], row[3], row[4], fill=row[5], outline=row[6], tags=tag)
        elif k == 'text':
            canvas.create_text(row[1], row[2], text=row[3], fill=row[4], font=(font, row[5], 'bold' if row[7] else 'normal'), anchor=row[6], tags=tag)

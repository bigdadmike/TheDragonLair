"""static_overlay.py - Dexter 12-07. A static picture (a PNG) with the animation drawn on top of it (owner 15:57).
The picture is painted once (tools: paint_hub.py); beside it sits NAME.overlay.json, which says what moves:
  Lights: {X, Y, Colour, Kind star|window|beacon|pad, Period s, Phase 0..1}   a dot that twinkles, flickers or blinks
  Glows:  {X, Y, R, Colour, Period, Low, High}                               a soft disc that breathes (drive, hall, hatch)
  Movers: {From [x,y], To [x,y], Seconds, Every, Colour, Light}              something that crosses, once every Every s
  Rain:   {Count, Colour, Slant, Speed}                                      streaks (drawn only when the port has weather)
  Pad:    [x0, y, x1, y]                                                     the empty pad: the game draws her ship there
ops(overlay, t) is pure: it returns what to draw at time t as (kind, x, y, r, colour, alpha) rows, in picture pixels.
StaticScene is the Tk side: canvas image + canvas items, one after() tick, about 12 a second. No PIL at run time."""
import json, math


def _h(i, j):
    n = (i * 73856093) ^ (j * 19349663)
    n = (n ^ (n >> 13)) * 1274126177 & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.0


def load(path):
    with open(path, encoding='utf-8') as h:
        return json.load(h)


def ops(ov, t, rain=True):
    out = []
    for i, l in enumerate(ov.get('Lights', [])):
        ph = (t / l['Period'] + l.get('Phase', 0)) % 1.0
        k = l['Kind']
        if k == 'beacon':
            a = 1.0 if ph < 0.18 else 0.0
        elif k == 'pad':
            a = 1.0 if ph < 0.25 else 0.25                       # the pad lamps chase along the edge
        elif k == 'star':
            a = 0.5 + 0.5 * math.sin(ph * 6.283)
        else:                                                    # a window: on most of the time, now and then it goes out
            a = 0.0 if ph > 0.86 else 1.0
        if a > 0.05:
            out.append(('dot', l['X'], l['Y'], 2 if k in ('beacon', 'pad') else 1, l['Colour'], a))
    for g in ov.get('Glows', []):
        a = g['Low'] + (g['High'] - g['Low']) * (0.5 + 0.5 * math.sin(t / g['Period'] * 6.283))
        out.append(('glow', g['X'], g['Y'], g['R'], g['Colour'], a))
    for m in ov.get('Movers', []):
        u = (t % m['Every']) / m['Seconds']
        if u <= 1.0:
            x = m['From'][0] + (m['To'][0] - m['From'][0]) * u
            y = m['From'][1] + (m['To'][1] - m['From'][1]) * u
            out.append(('ship', x, y, 5, m['Colour'], 1.0))
            if int(t * 3) % 2:
                out.append(('dot', x + 5, y, 1, m['Light'], 1.0))
    r = ov.get('Rain')
    if rain and r:
        W, H = ov['Size']
        for i in range(r['Count']):
            y = (_h(i, 1) * H + t * r['Speed'] * (20 + 20 * _h(i, 3))) % H
            x = (_h(i, 2) * W + y * r['Slant']) % W
            out.append(('rain', x, y, 5, r['Colour'], 0.35))
    return out


def _mix(c, a, bg=(10, 12, 24)):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(bg[i] + (v[i] - bg[i]) * a) for i in range(3))


class StaticScene:
    """canvas: a tk.Canvas. png, overlay_json: paths. zoom: integer. view_w: the canvas width on show (the picture's
    middle is shown). pad(): where the game should stand her ship, in canvas pixels. Call start(); stop() before the canvas goes."""
    def __init__(self, canvas, png, overlay_json, x=0, y=0, zoom=1, rain=True, view_w=None):
        import tkinter as tk
        self.c, self.x, self.y, self.z, self.rain = canvas, x, y, zoom, rain
        self.img = tk.PhotoImage(file=png)
        if zoom > 1:
            self.img = self.img.zoom(zoom, zoom)
        self.ov = load(overlay_json)
        # the picture is wider than most windows: show its middle (view_w = the width on show, in canvas pixels)
        self.off = max(0, (self.ov['Size'][0] * zoom - view_w) // 2) if view_w else 0
        self.x = x = x - self.off
        self.c.create_image(x, y, image=self.img, anchor='nw', tags='static')
        self.t, self.job = 0.0, None
        self.view = (x + self.off, x + self.off + view_w) if view_w else None      # Doc SF-58: lights outside the window on show are not drawn

    def pad(self):
        x0, y0, x1, y1 = self.ov.get('Pad', [0, 0, 0, 0])
        return (self.x + x0 * self.z, self.y + y0 * self.z, self.x + x1 * self.z, self.y + y1 * self.z)

    def seats(self):
        """Where the faces go (the overlay's "Seats", the captain's first), in canvas pixels: each is a face's bottom middle."""
        return [(self.x + sx * self.z, self.y + sy * self.z) for sx, sy in self.ov.get('Seats', [])]

    def tick(self):
        c, z = self.c, self.z
        try:
            c.delete('ov')
        except Exception:                                      # the canvas has gone
            self.job = None
            return
        for kind, x, y, r, colour, a in ops(self.ov, self.t, self.rain):
            X, Y = self.x + x * z, self.y + y * z
            if self.view and not (self.view[0] <= X <= self.view[1] - 4):
                continue
            if kind == 'dot':
                c.create_rectangle(X - r * z // 2, Y - r * z // 2, X + (r + 1) * z // 2, Y + (r + 1) * z // 2, fill=_mix(colour, a), outline='', tags='ov')
            elif kind == 'glow':                                 # Tk has no alpha: three stippled discs, big to small
                for k, st in ((1.0, 'gray12'), (0.66, 'gray25'), (0.33, 'gray50')):
                    if a > (0.15 if k == 1.0 else 0.25 if k == 0.66 else 0.4) or k == 1.0:
                        c.create_oval(X - r * z * k, Y - r * z * k * 0.7, X + r * z * k, Y + r * z * k * 0.7, fill=colour, outline='', stipple=st, tags='ov')
            elif kind == 'ship':
                c.create_polygon(X - 7 * z, Y, X - 2 * z, Y - 2 * z, X + 6 * z, Y - z, X + 7 * z, Y + z, X - 5 * z, Y + z, fill=colour, outline='', tags='ov')
            elif kind == 'rain':
                c.create_line(X, Y, X - z, Y + r * z, fill=_mix(colour, a), tags='ov')
        self.t += 0.085
        try:
            self.job = c.after(85, self.tick)
        except Exception:
            self.job = None

    def start(self):
        if not self.job:
            self.tick()

    def stop(self):
        if self.job:
            self.c.after_cancel(self.job)
            self.job = None

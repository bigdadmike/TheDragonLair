"""cutscene_tk.py - plays ashfall_ansi's cut scenes in a Tk window (Dexter, 2026-12-02). A draft for Doc to wire in.

    python cutscene_tk.py [scene ...]          plays them in turn (default: all); click or any key skips

Two ways to draw, chosen at start:
  'text'   the ANSI look exactly: a Text widget, one character a cell, coloured runs. Needs a font with the braille
           block (U+2800-28FF): Cascadia Mono or Cascadia Code (Windows 11 Terminal's font), DejaVu Sans Mono.
  'pixel'  no font needed: each cell's 2 x 4 braille dots become small round dots on a Canvas image, over the cell's
           background; letters (the captions) are drawn as Canvas text. Used when no braille font is installed.
Embed: CutScene(parent, names, on_done).pack(...) inside the game's window.
"""
import sys
import tkinter as tk
import tkinter.font as tkfont

from . import ashfall_ansi as A
from .ansi_core import BRAILLE                   # AF-R2 (Dexter 12-09): the pixel path needs the dot bits; ashfall_ansi does not re-export them

BRAILLE_FONTS = ('Cascadia Mono', 'Cascadia Code', 'DejaVu Sans Mono', 'Noto Sans Mono', 'Fira Code', 'JetBrains Mono')
TEXT_FONTS = ('Cascadia Mono', 'Consolas', 'DejaVu Sans Mono', 'Courier New')


def _q(h, step=6):
    r, g, b = A.rgb(h)
    return '#%02x%02x%02x' % (r // step * step, g // step * step, b // step * step)


SMOOTH_T = 36                                     # AF-R3: neighbours closer than this (each channel) blend; farther is an edge
VW = [abs((r + 0.5) / 4 - 0.5) for r in range(4)]   # how far each of a cell's 4 pixel rows sits from its centre


def plain_rows(cells):
    """The pixel picture as it was (AF-R2): each cell's background flat under its dots."""
    rows = []
    for y in range(A.SH):
        cy, r = y >> 2, y & 3
        line = []
        for x in range(A.SW):
            g, f, b = cells[cy][x >> 1]
            o = ord(g) - 0x2800
            on = 0 <= o <= 0xff and o & BRAILLE[r][x & 1]
            line.append(f if on else b)
        rows.append('{' + ' '.join(line) + '}')
    return rows


def smooth_rows(cells, rgb=A.rgb):
    """AF-R3 (Dexter 12-09): the pixel picture with its haze smoothed. The dots (the drawing) stay crisp square pixels; under
    them each cell's background is blended with its neighbours' (3/4 its own, a quarter-ish theirs, by where the pixel sits),
    but only where the neighbour is close in colour, so a horizon or a wall edge stays hard. Pure Python, about 20 ms a frame."""
    H, Wd = len(cells), len(cells[0])
    cache = {}
    def col(h):
        v = cache.get(h)
        if v is None:
            v = cache[h] = rgb(h)
        return v
    grid = [[col(b) for (g, f, b) in row] for row in cells]
    def close(a, b):
        return abs(a[0]-b[0]) <= SMOOTH_T and abs(a[1]-b[1]) <= SMOOTH_T and abs(a[2]-b[2]) <= SMOOTH_T
    # horizontal pass: per cell two pixel colours (left, right), 3/4 me + 1/4 neighbour if close
    hp = []
    for y in range(H):
        gr = grid[y]; out = []
        for x in range(Wd):
            me = gr[x]
            l = gr[x-1] if x > 0 and close(gr[x-1], me) else me
            r = gr[x+1] if x < Wd-1 and close(gr[x+1], me) else me
            out.append(((3*me[0]+l[0])/4, (3*me[1]+l[1])/4, (3*me[2]+l[2])/4))
            out.append(((3*me[0]+r[0])/4, (3*me[1]+r[1])/4, (3*me[2]+r[2])/4))
        hp.append(out)
    rows = []
    hexes = {}
    for y in range(A.SH):
        cy, r = y >> 2, y & 3
        ny = cy - 1 if r < 2 else cy + 1
        w = VW[r]; ws = 1 - w
        row = cells[cy]; hr = hp[cy]; gr = grid[cy]
        hn = hp[ny] if 0 <= ny < H else None; gn = grid[ny] if hn else None
        bits = BRAILLE[r]; line = []
        for x in range(A.SW):
            cx = x >> 1
            g, f, b = row[cx]; o = ord(g) - 0x2800
            if 0 <= o <= 0xff and o & bits[x & 1]:
                line.append(f); continue
            a = hr[x]
            if hn is not None and close(gn[cx], gr[cx]):
                n = hn[x]
                c = (int(ws*a[0]+w*n[0]+.5), int(ws*a[1]+w*n[1]+.5), int(ws*a[2]+w*n[2]+.5))
            else:
                c = (int(a[0]+.5), int(a[1]+.5), int(a[2]+.5))
            h = hexes.get(c)
            if h is None:
                h = hexes[c] = '#%02x%02x%02x' % c
            line.append(h)
        rows.append('{' + ' '.join(line) + '}')
    return rows


class CutScene(tk.Frame):
    def __init__(self, parent, names, on_done=None, fps=12, ship='Marigold', mode=None, size=11, smooth=True):
        tk.Frame.__init__(self, parent, bg='#020308')
        self.names, self.on_done, self.fps, self.ship = list(names), on_done, fps, ship
        self.smooth = smooth                                    # AF-R3: smoothed haze under crisp dots ('--flat' turns it off)
        fams = set(tkfont.families(self))
        bf = next((f for f in BRAILLE_FONTS if f in fams), None)
        self.mode = mode or 'pixel'                             # AF-R2 (Dexter 12-09, the remaster): crisp square pixels by default; 'text' (braille) on ask
        if self.mode == 'text':
            self.font = tkfont.Font(self, family=bf or TEXT_FONTS[0], size=size)
            self.view = tk.Text(self, width=A.W, height=A.H, bg='#020308', bd=0, highlightthickness=0, font=self.font,
                                cursor='arrow', padx=0, pady=0, spacing1=0, spacing3=0, wrap='none')
            self.tags = set()
        else:
            self.zoom = 4
            self.view = tk.Canvas(self, width=A.SW * self.zoom, height=A.SH * self.zoom, bg='#020308', highlightthickness=0)
            self.font = tkfont.Font(self, family=next((f for f in TEXT_FONTS if f in fams), 'Courier'), size=size)
        self.view.pack()
        for w in (self, self.view):
            w.bind('<Button-1>', self.skip)
            w.bind('<Key>', self.skip)
        self.after_id = None
        self.next_scene()

    # flow
    def next_scene(self):
        if not self.names:
            if self.on_done:
                self.on_done()
            return
        name = self.names.pop(0)
        self.fn, self.secs = A.SCENES[name][0], A.SCENES[name][1]
        self.i = 0
        self.tick()

    def skip(self, _e=None):
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        self.next_scene()

    def tick(self):
        t = self.i / float(self.fps)
        if t >= self.secs:
            self.after_id = None
            self.next_scene()
            return
        k = min(1.0, t / 0.6, (self.secs - t) / 0.5)
        cells = A.fade(self.fn(t, self.ship).cells(), k)
        (self.draw_text if self.mode == 'text' else self.draw_pixel)(cells)
        self.i += 1
        self.after_id = self.after(max(1, int(1000 / self.fps) - 20), self.tick)

    # the two ways to draw
    def draw_text(self, cells):
        v = self.view
        v.configure(state='normal')
        v.delete('1.0', 'end')
        args = []
        for y, row in enumerate(cells):
            run, cur = [], None
            for g, f, b in row:
                tag = 'c' + _q(f)[1:] + _q(b)[1:]
                if tag != cur:
                    if run:
                        args += [''.join(run), cur]
                    run, cur = [], tag
                    if tag not in self.tags:
                        v.tag_configure(tag, foreground=_q(f), background=_q(b))
                        self.tags.add(tag)
                run.append(g)
            args += [''.join(run) + ('\n' if y < A.H - 1 else ''), cur]
        v.insert('end', *args)
        v.configure(state='disabled')

    def draw_pixel(self, cells):
        z = self.zoom
        rows = smooth_rows(cells) if self.smooth else plain_rows(cells)   # AF-R3: the haze smoothed, the dots crisp
        self.view.delete('all')
        self._img = tk.PhotoImage(width=A.SW, height=A.SH)
        self._img.put(' '.join(rows))
        self._big = self._img.zoom(z, z)
        self.view.create_image(0, 0, image=self._big, anchor='nw')
        cw, ch = 2 * z, 4 * z
        for y, row in enumerate(cells):                       # letters, frames and stars: one per cell, on the cell
            for x, (g, f, b) in enumerate(row):
                if g != ' ' and not 0x2800 <= ord(g) <= 0x28ff:
                    self.view.create_text(x * cw + cw // 2, y * ch + ch // 2, text=g, fill=f, font=self.font)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    mode = 'pixel' if '--pixel' in sys.argv else ('text' if '--text' in sys.argv else None)
    root = tk.Tk()
    root.title('Ashfall - cut scenes')
    root.configure(bg='#020308')
    c = CutScene(root, args or list(A.SCENES), on_done=root.destroy, mode=mode, smooth='--flat' not in sys.argv)
    c.pack()
    c.focus_set()
    root.mainloop()

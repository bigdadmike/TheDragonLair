"""matrixview.py - the Lattice, drawn (owner 2026-11-25 23:33 "detailed netrunning, the real focus of the game... impress
me"; 23:34 "mechwarrior is a great example for our interface too").

A cockpit around an isometric view of the system you are in, the way MechWarrior framed the battlefield:
  - the viewport: the system's floor grid, each node a neon structure by kind (a gate, a pylon, a data vault, a security
    tower), its ICE wrapped round it (walls for a Barrier, a sweeping eye for a Sentry, blades for Attack, a black aura
    for Black, orbiting tracers), links with data packets running along them, you (amber), the hunter (red), a rival
    (cyan), the objective (a gold pyramid). Click a node to lock it as your target; double-click to do its first move.
  - TRACE across the top like a heat gauge, ALARM beside it, the system's name and the hunter's clock.
  - left MFD: your face, handle and the deck's integrity as a damage readout; the crew on the run.
  - right MFD: TARGET LOCK - the node, its ICE (type, strength pips, protocol), your odds with each program, and
    every move you can make on it as a button.
  - bottom: the cyberdeck's programs as weapon groups, each with its recycle bar; keys 1-9 fire them at the target.
  - top right: radar - the whole system as blips with a sweep.
  - the handshake opens as a code panel over the viewport: digit keys, the guesses so far with pegs.
  - the outcome of each move floats up over its node (BROKEN, FAILED, 33 / 90, BITE).
Palette cycling, the old way: packets, glows and the alarm wash are canvas tags whose colours rotate every frame, so the
picture moves without being redrawn. The view only ever sends commands the move list offers (App.do), so it can do
nothing the game would not."""
import math
import re

from . import matrix, portrait

FRAME_MS = 50
CYCLE = ['#0B3D35', '#11604F', '#18866E', '#20B08F', '#2EE6A0', '#9CFFE0', '#2EE6A0', '#20B08F', '#18866E', '#11604F']
ALARM_CYCLE = ['#3A0A0A', '#5C1010', '#801818', '#A82020', '#D82A2A', '#FF4040', '#D82A2A', '#A82020', '#801818', '#5C1010']
ICE_RGB = {'barrier': '#FF8A2A', 'sentry': '#FFE14D', 'attack': '#FF3B3B', 'black': '#B04CFF', 'tracer': '#28E0FF'}
SKIN_COLOURS = ['#FF4040', '#2EE6A0', '#3C7BFF', '#FFD34D', '#FF2BD6', '#28E0FF', '#FF8A2A', '#FFFFFF', '#B04CFF']
SKIN_NAMES = {'colours': ['red', 'green', 'blue', 'yellow', 'magenta', 'cyan', 'orange', 'white', 'violet'],
              'glyphs': ['triangle', 'circle', 'square', 'diamond', 'star', 'cross', 'hex', 'bar', 'ring']}
HUD = {'Bezel': '#1C2126', 'Bezel2': '#2B3238', 'Rivet': '#6B747C', 'Glass': '#041014', 'Line': '#1E6B5A', 'Text': '#9CFFE0', 'Dim': '#4E8C7C',
       'Amber': '#FFB000', 'Red': '#FF4040', 'Cyan': '#28E0FF', 'Gold': '#FFD34D', 'Magenta': '#FF2BD6'}


def run_edge(mine, theirs):
    """'  (edge)' or '  (weak)' for a protocol match-up; brute beats logic, logic beats phantom, phantom beats brute."""
    beats = {'brute': 'logic', 'logic': 'phantom', 'phantom': 'brute'}
    if mine and theirs and beats.get(mine) == theirs:
        return '  EDGE'
    if mine and theirs and beats.get(theirs) == mine:
        return '  WEAK'
    return ''


def floater_from(lines, command):
    """What floats up over a node after a move: [(node id, text, colour key)]. Reads the move's own output lines."""
    out = []
    words = str(command).split()
    target = words[-1] if words and re.match(r'^n\d+$', words[-1]) else ''
    for line in lines:
        text = str(line)
        roll = re.match(r'^\s*\[ROLL\].*?: rolled (\d+), needed (\d+) or less.*\.\s*([A-Z ]+)\.$', text)
        if roll and target:
            out.append((target, '%s / %s  %s' % (roll.group(1), roll.group(2), roll.group(3)), 'Text'))
        elif 'HANDSHAKE ACCEPTED' in text or re.search(r' broke .+ on (n\d+)', text):
            node = re.search(r' on (n\d+)', text)
            out.append((node.group(1) if node else target, 'BROKEN', 'Text'))
        elif 'HANDSHAKE REFUSED' in text or re.search(r' failed against ', text):
            out.append((target, 'FAILED', 'Red'))
        elif 'hunter finds you' in text.lower():
            out.append(('', 'HUNTER BITE  trace +5  deck -2', 'Red'))
        elif text.startswith('Moved to '):
            out.append((text.split()[2].rstrip('.'), 'LINKED', 'Amber'))
        elif 'Copied' in text or 'COPIED' in text or 'objective' in text.lower() and 'done' in text.lower():
            out.append(('', 'OBJECTIVE', 'Gold'))
    return [(n, t, c) for n, t, c in out if t]


class MatrixView:
    def __init__(self, app, tk):
        self.app, self.tk = app, tk
        from . import rig
        self.win = rig.make_bay(app, 'THE LATTICE')                # inside the rig's frame (owner 09:33)
        self.win.title('The Lattice - Split Horizon')
        self.win.configure(bg='#000000')
        sw, sh = app.root.winfo_screenwidth(), app.root.winfo_screenheight()
        self.win.geometry('%dx%d+%d+%d' % (min(1600, int(sw * 0.86)), min(980, int(sh * 0.86)), int(sw * 0.07), int(sh * 0.05)))
        self.win.minsize(1100, 720)
        self.cv = tk.Canvas(self.win, bg='#000000', highlightthickness=0, bd=0, cursor='crosshair')
        self.cv.pack(fill='both', expand=True)
        self.model, self.target, self.phase, self.job = None, None, 0, None
        self.screen = {}            # node id -> (x, y) on the canvas
        self.floats = []            # [x, y, text, colour, age]
        self.typed = ''
        self.face = None
        self.closed = False
        self.cv.bind('<Configure>', lambda e: self.draw())
        self.win.bind('<Key>', self._key)
        self.win.protocol('WM_DELETE_WINDOW', self.close)
        self.job = self.app.root.after(FRAME_MS, self._tick)

    # ------------------------------------------------------------------ life

    def alive(self):
        return not self.closed and self.win.winfo_exists()

    def close(self):
        self.closed = True
        try:
            if self.job:
                self.app.root.after_cancel(self.job)
            self.win.destroy()
        except Exception:
            pass

    def update(self, model, lines=(), command=''):
        """A new picture of the run, and what the last move said (for the floating text)."""
        self.model = model
        if model is None:
            return self.draw()
        ids = {n['Id'] for n in model['Nodes']}
        open_on = (model['Handshake'] or model.get('Board') or {}).get('Node')
        if self.target not in ids or (open_on and self.target != open_on):
            self.target = open_on or self._default_target()
        if not model['Handshake']:
            self.typed = ''
        self.draw()
        for i, (node, text, color) in enumerate(floater_from(lines, command)):      # stacked, so two never overprint
            x, y = self.screen.get(node or model['Position'], (self.w / 2, self.h / 2))
            self.floats.append([x, y - 90 - 26 * i, text, HUD.get(color, color), -6 * i])

    def _default_target(self):
        m = self.model
        acts = [n for n in m['Nodes'] if n['Actions'] and not n['Here']]
        ice = [n for n in acts if n['Ice'] and n['Ice']['Up']]
        return (ice or acts or [n for n in m['Nodes'] if n['Here']])[0]['Id']

    # ------------------------------------------------------------------ input

    def _do(self, command, confirm=''):
        self.app.do(command, confirm)

    def _key(self, event):
        m = self.model
        if m is None:
            return
        if m['Handshake']:
            if event.char and event.char in '123456789'[:m['Handshake']['Symbols']]:
                return self._digit(event.char)
            if event.keysym == 'BackSpace':
                self.typed = self.typed[:-1]
                return self.draw()
            if event.keysym == 'Return':
                return self._send_guess()
            return None
        if event.keysym == 'Tab':
            known = [n['Id'] for n in m['Nodes'] if n['Known']]
            if known:
                at = known.index(self.target) if self.target in known else -1
                self.target = known[(at + 1) % len(known)]
                self.draw()
            return 'break'
        if event.char and event.char.isdigit() and event.char != '0':
            index = int(event.char) - 1
            if index < len(m['Deck']):
                self._fire(m['Deck'][index])
            return 'break'
        if event.keysym == 'Return':
            node = self._node(self.target)
            if node and node['Actions']:
                self._do(node['Actions'][0]['Command'], node['Actions'][0]['Confirm'])
        return None

    def _digit(self, d):
        hand = self.model['Handshake']
        if len(self.typed) < hand['Length']:
            self.typed += d
        self.draw()

    def _send_guess(self):
        hand = self.model['Handshake']
        if len(self.typed) == hand['Length']:
            guess, self.typed = self.typed, ''
            self.app.send(guess)

    def _fire(self, program):
        """A program key: at the target if it can be run there, or on its own (scan, shield, mask...)."""
        node = self._node(self.target)
        if node:
            act = next((a for a in node['Actions'] if a['Command'] == 'run %s %s' % (program['Id'], node['Id'])), None)
            if act:
                return self._do(act['Command'], act['Confirm'])
        if program['Self']:
            return self._do(program['Self']['Command'], program['Self']['Confirm'])
        if program['Category'] == 'Scanner':
            scan = next((a for a in self.model['General'] if a['Command'] == 'scan'), None)
            if scan:
                return self._do('scan')
        self._flash('%s: nothing to do at %s' % (program['Name'], self.target or 'the target'))

    def _flash(self, text):
        self.floats.append([self.w / 2, self.h / 2, text, HUD['Amber'], 0])

    def _node(self, node_id):
        return next((n for n in (self.model or {}).get('Nodes', []) if n['Id'] == node_id), None)

    def _click_node(self, node_id):
        self.target = node_id
        self.draw()

    def _double_node(self, node_id):
        node = self._node(node_id)
        self.target = node_id
        if node and node['Actions']:
            self._do(node['Actions'][0]['Command'], node['Actions'][0]['Confirm'])

    # ------------------------------------------------------------------ drawing helpers

    def _font(self, size, bold=False):
        """Pixel-sized (a negative Tk size), so the drawn screen keeps its layout on a 125% Windows screen (THE RIG)."""
        return self.app.pixel_font(size, bold)

    def _bezel(self, x0, y0, x1, y1, title=''):
        """A MechWarrior MFD: a steel bezel with rivets round a dark glass screen."""
        c = self.cv
        c.create_rectangle(x0, y0, x1, y1, fill=HUD['Bezel'], outline='#000000', width=2)
        c.create_line(x0 + 2, y0 + 2, x1 - 2, y0 + 2, fill=HUD['Bezel2'], width=2)
        for rx, ry in ((x0 + 7, y0 + 7), (x1 - 7, y0 + 7), (x0 + 7, y1 - 7), (x1 - 7, y1 - 7)):
            c.create_oval(rx - 2, ry - 2, rx + 2, ry + 2, fill=HUD['Rivet'], outline='')
        c.create_rectangle(x0 + 12, y0 + 22, x1 - 12, y1 - 12, fill=HUD['Glass'], outline=HUD['Line'])
        if title:
            c.create_text(x0 + 16, y0 + 12, text=title, anchor='w', fill=HUD['Amber'], font=self._font(9, True))
        return x0 + 18, y0 + 28, x1 - 18, y1 - 16

    def _gauge(self, x, y, w, value, top, label, ramp=True):
        """A segmented bar like a mech's heat scale: green, then amber, then red as it fills."""
        c = self.cv
        segments = 30
        share = value / float(max(1, top))
        c.create_text(x, y - 9, text=label, anchor='w', fill=HUD['Dim'], font=self._font(8, True))
        c.create_text(x + w, y - 9, text='%d / %d' % (value, top), anchor='e', fill=HUD['Text'], font=self._font(8, True))
        step = w / float(segments)
        for i in range(segments):
            lit = i < round(share * segments)
            at = i / float(segments)
            color = ('#2EE6A0' if at < 0.55 else '#FFB000' if at < 0.8 else '#FF4040') if ramp else HUD['Cyan']
            c.create_rectangle(x + i * step + 1, y, x + (i + 1) * step - 1, y + 12, fill=color if lit else '#0C1A18', outline='')

    def _prism(self, x, y, w, h, top, left, right, tags, outline):
        """An isometric box standing on (x, y): w its half width on the floor, h its height."""
        c = self.cv
        d = w / 2.0
        c.create_polygon(x - w, y - h, x, y - h + d, x, y + d, x - w, y, fill=left, outline=outline, tags=tags)
        c.create_polygon(x + w, y - h, x, y - h + d, x, y + d, x + w, y, fill=right, outline=outline, tags=tags)
        c.create_polygon(x - w, y - h, x, y - h - d, x + w, y - h, x, y - h + d, fill=top, outline=outline, tags=tags)

    # ------------------------------------------------------------------ the picture

    def draw(self):
        if not self.alive():
            return
        c = self.cv
        c.delete('all')
        self.w, self.h = max(1100, c.winfo_width()), max(520, c.winfo_height())      # a 1366 x 768 laptop: the deck strip stays on screen
        w, h = self.w, self.h
        m = self.model
        for i in range(24):                                                          # the sky of the net
            shade = int(4 + 18 * i / 24.0)
            c.create_rectangle(0, h * i / 24.0, w, h * (i + 1) / 24.0 + 1, fill='#%02X%02X%02X' % (0, shade // 2, shade), outline='')
        if m is None:
            c.create_text(w / 2, h / 2, text='NO CARRIER', fill=HUD['Red'], font=self._font(36, True))
            c.create_text(w / 2, h / 2 + 44, text='Jack in to see the Lattice.', fill=HUD['Dim'], font=self._font(12))
            return
        left_w, right_w, top_h, bottom_h = 270, 330, 86, 150
        view = (left_w, top_h, w - right_w, h - bottom_h)
        self._viewport(view)
        self._top_bar(0, 0, w, top_h)
        self._left_mfd(0, top_h, left_w, h - bottom_h)
        self._right_mfd(w - right_w, top_h, w, h - bottom_h)
        self._weapons(0, h - bottom_h, w, h)
        self._radar(0, top_h / 2.0, 36)
        if m['Handshake']:
            self._handshake(view)
        elif m.get('Board'):
            self._board(view)
        if m['Status'] != 'active':
            c.create_rectangle(view[0], view[1], view[2], view[3], fill='#000000', stipple='gray50', outline='')
            c.create_text((view[0] + view[2]) / 2, (view[1] + view[3]) / 2, text={'traced': 'TRACED', 'flatlined': 'FLATLINE', 'paused': 'ON HOLD: THE STREET'}.get(m['Status'], 'DISCONNECTED'),
                          fill=HUD['Red'] if m['Status'] in ('traced', 'flatlined') else HUD['Amber'], font=self._font(40, True))

    def _viewport(self, view):
        c, m = self.cv, self.model
        x0, y0, x1, y1 = view
        c.create_rectangle(x0, y0, x1, y1, fill='#01060A', outline='')
        grid = [n['Grid'] for n in m['Nodes']]
        sx = [matrix.iso(gx, gy)[0] for gx, gy in grid]
        sy = [matrix.iso(gx, gy)[1] for gx, gy in grid]
        span_x, span_y = (max(sx) - min(sx)) or 1, (max(sy) - min(sy)) or 1
        tile = 38 * min(1.6, max(0.55, min((x1 - x0 - 220) / float(span_x + 1), (y1 - y0 - 260) / float(span_y + 1))))
        tile = max(22.0, min(70.0, tile))
        cx = (x0 + x1) / 2.0 - (max(sx) + min(sx)) / 2.0 * tile / 38.0
        cy = (y0 + y1) / 2.0 + 60 - (max(sy) + min(sy)) / 2.0 * tile / 38.0
        k = tile / 38.0

        def at(gx, gy):
            px, py = matrix.iso(gx, gy, tile)
            return cx + px, cy + py
        # the floor: an iso grid that fades into the dark
        lo_x, hi_x = min(g[0] for g in grid) - 4, max(g[0] for g in grid) + 4
        lo_y, hi_y = min(g[1] for g in grid) - 5, max(g[1] for g in grid) + 5
        for gx in range(int(lo_x), int(hi_x) + 1):
            a, b = at(gx, lo_y), at(gx, hi_y)
            c.create_line(a[0], a[1], b[0], b[1], fill='#06231D' if gx % 3 else '#0A3A30', tags='floor')
        for gy in range(int(lo_y), int(hi_y) + 1):
            a, b = at(lo_x, gy), at(hi_x, gy)
            c.create_line(a[0], a[1], b[0], b[1], fill='#06231D' if gy % 3 else '#0A3A30', tags='floor')
        c.create_line(0, 0, 0, 0, tags='sweep')                                       # the scan line placeholder
        self.screen = {n['Id']: at(*n['Grid']) for n in m['Nodes']}
        self.k = k
        # links: a dark glow and a bright core; the packets run along them (palette cycling)
        for a, b in m['Ghost']:
            pa, pb = self.screen[a], self.screen[b]
            c.create_line(pa[0], pa[1], pb[0], pb[1], fill='#24303A', dash=(5, 6), width=2)
        for a, b in m['Links']:
            pa, pb = self.screen[a], self.screen[b]
            c.create_line(pa[0], pa[1], pb[0], pb[1], fill='#073A30', width=int(9 * k) + 1)
            c.create_line(pa[0], pa[1], pb[0], pb[1], fill='#2EE6A0', width=2)
            for p in range(4):
                c.create_oval(0, 0, 0, 0, fill='#9CFFE0', outline='', tags=('packet', 'pk-%s-%s-%d' % (a, b, p)))
        # nodes, back to front
        for n in sorted(m['Nodes'], key=lambda n: self.screen[n['Id']][1]):
            self._node_art(n, *self.screen[n['Id']])
        if m['Hunter'] and m['Hunter']['At'] in self.screen:
            self._hunter(*self.screen[m['Hunter']['At']])
        if m['Rival'] and m['Rival']['At'] in self.screen:
            rx, ry = self.screen[m['Rival']['At']]
            rx += 34 * k
            c.create_polygon(rx - 10, ry, rx, ry - 26, rx + 10, ry, fill='#0A3E48', outline=HUD['Cyan'], width=2)
            c.create_text(rx, ry + 12, text=m['Rival']['Name'].upper(), fill=HUD['Cyan'], font=self._font(8, True))
        here = self.screen.get(m['Position'])
        if here:
            self._avatar(*here)
        # the log ribbon at the foot of the view
        lines = m['Log'][-3:]
        for i, line in enumerate(lines):
            c.create_text(x0 + 14, y1 - 14 - 16 * (len(lines) - 1 - i), text=line[:110], anchor='w', fill=HUD['Dim'] if i < len(lines) - 1 else HUD['Text'],
                          font=self._font(9))

    def _node_art(self, n, x, y):
        c, k = self.cv, self.k
        tag = 'node-%s' % n['Id']
        target = n['Id'] == self.target
        if n['Ley']:
            c.create_oval(x - 50 * k, y - 16 * k, x + 50 * k, y + 16 * k, outline='#C9A8FF' if n['Ley'] == 2 else '#6FE3D8', width=2, tags=tag)
        if n['Known']:
            for r, col in ((46, '#021A15'), (38, '#04271F'), (30, '#06362B')):  # the pad's glow, darkest outside
                c.create_oval(x - r * k, y - r * 0.36 * k, x + r * k, y + r * 0.36 * k, fill=col, outline='', tags=tag)
        c.create_oval(x - 34 * k, y - 12 * k, x + 34 * k, y + 12 * k, outline='#0F4F42', width=2, tags=tag)   # its pad
        if target:
            c.create_oval(x - 42 * k, y - 15 * k, x + 42 * k, y + 15 * k, outline=HUD['Amber'], width=2, dash=(6, 4), tags=(tag, 'lock'))
        edge = '#2EE6A0'
        if n['Here']:
            edge = HUD['Amber']
        elif n['Ice'] and n['Ice']['Up']:
            edge = ICE_RGB[n['Ice']['Color']]
        if n['Shape'] == 'ghost':
            w, hh = 16 * k, 58 * k
            d = w / 2
            for pts in ((x - w, y - hh, x, y - hh + d, x, y + d, x - w, y), (x + w, y - hh, x, y - hh + d, x, y + d, x + w, y)):
                c.create_polygon(*pts, fill='', outline='#3B4A55', dash=(3, 3), tags=tag)
            c.create_text(x, y - hh / 2, text='?', fill='#6B7A85', font=self._font(int(14 * k) + 6, True), tags=tag)
        elif n['Shape'] == 'gate':                                   # a gateway: two posts and a lintel
            for dx in (-18 * k, 18 * k):
                self._prism(x + dx, y, 7 * k, 70 * k, '#1E5A4C', '#0B2A24', '#123C33', tag, edge)
            self._prism(x, y - 62 * k, 26 * k, 10 * k, '#2A7A66', '#0E3A30', '#155247', tag, edge)
            c.create_rectangle(x - 9 * k, y - 50 * k, x + 9 * k, y - 4 * k, fill='', outline='', tags=(tag, 'glow'))
        elif n['Shape'] == 'pylon':                                  # a junction: a tall pylon with a ring
            self._prism(x, y, 12 * k, 92 * k, '#1E5A4C', '#0B2A24', '#123C33', tag, edge)
            c.create_oval(x - 24 * k, y - 66 * k, x + 24 * k, y - 54 * k, outline=edge, width=2, tags=(tag, 'glow'))
        elif n['Shape'] == 'vault':                                  # a data store: stacked blocks
            self._prism(x, y, 26 * k, 26 * k, '#1E5A4C', '#0B2A24', '#123C33', tag, edge)
            self._prism(x, y - 26 * k, 20 * k, 22 * k, '#24705E', '#0E3A30', '#155247', tag, edge)
            self._prism(x, y - 48 * k, 14 * k, 16 * k, '#2E8A73', '#11483B', '#1A6655', tag, edge)
        else:                                                        # security: a tower with a blinking light
            self._prism(x, y, 16 * k, 112 * k, '#3A1E1E', '#1E0B0B', '#2A1212', tag, edge)
            c.create_oval(x - 5 * k, y - 128 * k, x + 5 * k, y - 118 * k, fill=HUD['Red'], outline='', tags=(tag, 'blink'))
        if n['Ice']:
            self._ice(n, x, y)
        if n['Objective']:
            top = y - (150 if n['Shape'] == 'tower' else 120) * k
            color = '#2EE6A0' if n['Done'] else HUD['Gold']
            c.create_polygon(x, top - 18 * k, x - 12 * k, top, x + 12 * k, top, fill='', outline=color, width=2, tags=(tag, 'objective'))
            c.create_text(x, top - 28 * k, text='DONE' if n['Done'] else 'OBJECTIVE', fill=color, font=self._font(8, True), tags=tag)
        if n['Loot'] and not n['Looted']:
            c.create_text(x + 30 * k, y - 20 * k, text='%d cr' % n['Loot'], fill=HUD['Gold'], font=self._font(8, True), tags=tag)
        if n.get('Trap'):                                            # a trap your scan found (owner 00:31)
            tx, ty = x - 34 * k, y - 30 * k
            c.create_polygon(tx, ty - 14, tx - 12, ty + 8, tx + 12, ty + 8, fill='#3A0A0A', outline=HUD['Red'], width=2, tags=(tag, 'blink'))
            c.create_text(tx, ty, text='!', fill=HUD['Red'], font=self._font(10, True), tags=tag)
            c.create_text(tx, ty + 18, text={'tripwire': 'TRIPWIRE', 'honeypot': 'HONEYPOT', 'mirror': 'MIRROR'}.get(n['Trap'], 'TRAP'),
                          fill=HUD['Red'], font=self._font(7, True), tags=tag)
        label = n['Id'] + ('  ' + n['Kind'].upper() if n['Kind'] else '')
        c.create_text(x, y + 22 * k + 6, text=label, fill=edge if n['Known'] else '#4A5A66', font=self._font(9, True), tags=tag)
        c.tag_bind(tag, '<Button-1>', lambda e, i=n['Id']: self._click_node(i))
        c.tag_bind(tag, '<Double-Button-1>', lambda e, i=n['Id']: self._double_node(i))

    def _ice(self, n, x, y):
        """The ICE round a node. Broken or slipped ICE lies in grey shards."""
        c, k, ice = self.cv, self.k, n['Ice']
        tag = 'node-%s' % n['Id']
        color = ICE_RGB[ice['Color']]
        if not ice['Up']:
            for i in range(6):
                a = i * math.pi / 3
                px, py = x + math.cos(a) * 36 * k, y + math.sin(a) * 13 * k
                c.create_polygon(px - 4, py, px, py - 7, px + 5, py + 1, fill='#3A4148', outline='', tags=tag)
            return
        layers = max(1, min(4, ice['Strength'] // 2 + 1))
        if ice['Type'] == 'Barrier':                                 # hexagonal walls, one ring a pair of strength
            for layer in range(layers):
                r, hh = (38 + 8 * layer) * k, (40 + 10 * layer) * k
                pts = []
                for i in range(7):
                    a = i * math.pi / 3 + math.pi / 6
                    pts.append((x + math.cos(a) * r, y + math.sin(a) * r * 0.36))
                for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                    c.create_polygon(ax, ay, bx, by, bx, by - hh, ax, ay - hh, fill='', outline=color, width=1, tags=(tag, 'icewall'))
        elif ice['Type'] == 'Sentry':                                # an eye above the node, its beam sweeping (animated)
            ey = y - 104 * k
            c.create_oval(x - 16 * k, ey - 9 * k, x + 16 * k, ey + 9 * k, fill='#2A2400', outline=color, width=2, tags=tag)
            c.create_oval(x - 5 * k, ey - 5 * k, x + 5 * k, ey + 5 * k, fill=color, outline='', tags=tag)
            c.create_polygon(x, ey, x, ey, x, ey, fill='', outline=color, tags=(tag, 'beam', 'beam-%s' % n['Id']))
            self._beam = getattr(self, '_beam', {})
            self._beam[n['Id']] = (x, ey, k)
        elif ice['Type'] == 'Attack':                                # blades turning round it
            for i in range(4 + layers * 2):
                c.create_polygon(0, 0, 0, 0, 0, 0, fill=color, outline='', tags=(tag, 'blade', 'blade-%s-%d' % (n['Id'], i)))
            self._blades = getattr(self, '_blades', {})
            self._blades[n['Id']] = (x, y, k, 4 + layers * 2)
        elif ice['Type'] == 'Black':                                 # a black aura that breathes
            for layer in range(layers + 1):
                r = (40 + 10 * layer) * k
                c.create_oval(x - r, y - 90 * k - r * 0.6, x + r, y - 90 * k + r * 0.6, outline=color, width=2, tags=(tag, 'aura'))
            c.create_oval(x - 18 * k, y - 100 * k, x + 18 * k, y - 80 * k, fill='#000000', outline=color, tags=tag)
        else:                                                        # tracers: dots on an orbit
            for i in range(3 + layers):
                c.create_oval(0, 0, 0, 0, fill=color, outline='', tags=(tag, 'tracer', 'tr-%s-%d' % (n['Id'], i)))
            self._tracers = getattr(self, '_tracers', {})
            self._tracers[n['Id']] = (x, y, k, 3 + layers)
        c.create_text(x + 46 * k, y - 76 * k, text='%s %d' % (ice['Type'].upper(), ice['Strength']), anchor='w', fill=color, font=self._font(9, True), tags=tag)

    def _avatar(self, x, y):
        """You: an amber persona standing on the node, with a ring on the floor."""
        c, k = self.cv, self.k
        y += 16 * k                                                   # it stands at the front of the node's pad
        x -= 22 * k
        for r, col in ((30, '#2A1A00'), (24, '#4A3000')):           # a warm glow under it
            c.create_oval(x - r * k, y - r * 0.36 * k, x + r * k, y + r * 0.36 * k, fill=col, outline='')
        c.create_oval(x - 22 * k, y - 8 * k, x + 22 * k, y + 8 * k, outline=HUD['Amber'], width=3, tags='me-ring')
        c.create_polygon(x - 9 * k, y - 4 * k, x, y - 40 * k, x + 9 * k, y - 4 * k, fill='#3A2600', outline=HUD['Amber'], width=2, tags='me')
        c.create_polygon(x, y - 56 * k, x - 7 * k, y - 48 * k, x, y - 40 * k, x + 7 * k, y - 48 * k, fill=HUD['Amber'], outline='#FFFFFF', tags='me')
        c.create_text(x, y - 66 * k, text=self.model['Handle'].upper(), fill=HUD['Amber'], font=self._font(8, True), tags='me')

    def _hunter(self, x, y):
        c, k = self.cv, self.k
        hx, hy = x - 30 * k, y + 4 * k
        for i in range(8):                                           # legs
            a = (i / 8.0) * math.pi * 2
            c.create_line(hx, hy - 8 * k, hx + math.cos(a) * 20 * k, hy - 8 * k + math.sin(a) * 9 * k, fill=HUD['Red'], width=2, tags='hunter')
        c.create_oval(hx - 11 * k, hy - 18 * k, hx + 11 * k, hy + 2 * k, fill='#300000', outline=HUD['Red'], width=2, tags='hunter')
        c.create_oval(hx - 3 * k, hy - 11 * k, hx + 3 * k, hy - 5 * k, fill='#FF9090', outline='', tags=('hunter', 'blink'))
        nxt = self.model['Hunter']['Next']
        c.create_text(hx, hy + 14 * k, text='HUNTER  %s' % ('MOVES NOW' if nxt == 0 else 'moves in %d' % nxt), fill=HUD['Red'], font=self._font(8, True))

    # ------------------------------------------------------------------ the cockpit

    def _top_bar(self, x0, y0, x1, y1):
        c, m = self.cv, self.model
        c.create_rectangle(x0, y0, x1, y1, fill=HUD['Bezel'], outline='#000000')
        c.create_line(x0, y1 - 2, x1, y1 - 2, fill=HUD['Bezel2'], width=3)
        c.create_text(x0 + 18, y0 + 18, text=m['System'].upper(), anchor='w', fill=HUD['Amber'], font=self._font(14, True))
        c.create_text(x0 + 18, y0 + 40, text='TIER %d   NODE %s   %s' % (m['Tier'], m['Position'], 'HANDSHAKE OPEN' if m['Handshake'] else m['Status'].upper()),
                      anchor='w', fill=HUD['Dim'], font=self._font(9, True))
        width = (x1 - 130) - 420
        self._gauge(420, y0 + 26, width * 0.62, m['Trace'], m['TraceMax'], 'TRACE')
        self._gauge(420 + width * 0.66, y0 + 26, width * 0.34, m['Alarm'], m['AlarmMax'], 'ALARM')
        if m['Hunter']:
            c.create_text(420, y0 + 62, text='HUNTER at %s - one link every %d ticks - next in %d' % (m['Hunter']['At'], m['Hunter']['Every'], m['Hunter']['Next']),
                          anchor='w', fill=HUD['Red'], font=self._font(9, True), tags='blink')
        else:
            c.create_text(420, y0 + 62, text=m['Title'][:120], anchor='w', fill=HUD['Dim'], font=self._font(9))

    def _left_mfd(self, x0, y0, x1, y1):
        c, m = self.cv, self.model
        ax, ay, bx, by = self._bezel(x0 + 4, y0 + 4, x1 - 4, y1 - 4, 'PERSONA')
        compact = by - ay < 430                       # a short screen (1366 x 768): a smaller face, no key list
        scale = 4 if compact else 6
        who = m.get('Decker') or {'You': True, 'Id': 'you'}
        if self.face is None or getattr(self, 'face_scale', 6) != scale or getattr(self, 'face_who', 'you') != who['Id']:
            state = self.app.game['State'] if self.app.game else {}
            if who['You']:
                seed, gender = portrait.for_state(state)
                self.face = portrait.photo(self.tk, self.win, seed, state.get('Implants', []), 'decker', scale, '', gender)
            else:                                     # SH2: Sable (crew) is in the net with your deck
                self.face = portrait.photo(self.tk, self.win, who['Name'].lower(), (), 'decker', scale, '', who.get('Gender', ''))
            self.face_scale, self.face_who = scale, who['Id']
        fw, fh = 12 * scale + 1, 14 * scale + 2             # half the portrait (24 x 28 pixels) at this scale
        c.create_image((ax + bx) / 2, ay + 8 + fh, image=self.face)
        c.create_rectangle((ax + bx) / 2 - fw, ay + 7, (ax + bx) / 2 + fw, ay + 9 + 2 * fh, outline=HUD['Line'])
        c.create_text((ax + bx) / 2, ay + 24 + 2 * fh, text=m['Handle'].upper(), fill=HUD['Amber'], font=self._font(12, True))
        if not who['You']:                            # SH2: whose hands are on the deck
            c.create_text((ax + bx) / 2, ay + 42 + 2 * fh, text='BOT PLAYING: CLICK HER FACE ON THE RIBBON' if who.get('Bot') else 'YOU ARE PLAYING HER PART',
                          fill='#7DFF8A' if who.get('Bot') else HUD['Amber'], font=self._font(7, True))
        # the deck's integrity as a damage readout: a cyberdeck in blocks, lit while whole
        y = ay + 46 + 2 * fh + (0 if who['You'] else 14)
        c.create_text(ax, y, text='DECK INTEGRITY', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
        blocks = m['IntegrityMax']
        bw = (bx - ax) / float(max(1, blocks))
        for i in range(blocks):
            ok = i < m['Integrity']
            color = ('#2EE6A0' if m['Integrity'] > blocks * 0.5 else '#FFB000' if m['Integrity'] > 1 else HUD['Red']) if ok else '#2A1212'
            c.create_rectangle(ax + i * bw + 2, y + 10, ax + (i + 1) * bw - 2, y + 34, fill=color, outline='#000000')
        c.create_text(bx, y, text='%d / %d' % (m['Integrity'], m['IntegrityMax']), anchor='e', fill=HUD['Text'], font=self._font(8, True))
        y += 54
        if m['Crew']:
            c.create_text(ax, y, text='CREW ON THE RUN', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
            for i, name in enumerate(m['Crew'][:5]):
                c.create_text(ax + 8, y + 18 + 16 * i, text=name, anchor='w', fill=HUD['Text'], font=self._font(9))
            y += 22 + 16 * len(m['Crew'][:5])
        if not compact:
            c.create_text(ax, min(by - 70, y + 6), text='KEYS', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
            for i, line in enumerate(('click: lock a target', 'double-click: its first move', '1-9: fire a program at it', 'Tab: next target   Enter: go')):
                c.create_text(ax + 4, min(by - 70, y + 6) + 16 + 14 * i, text=line, anchor='w', fill='#5FA08F', font=self._font(8))
        # the COMM LOG (THE RIG: the Lattice opens inside the frame, over the console, so the console's last lines show here,
        # the way Fallout keeps its message box on the interface bar)
        top = (min(by - 70, y + 6) + 16 + 14 * 4 + 14) if not compact else y + 6
        if by - top > 60:
            c.create_text(ax, top, text='COMM LOG', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
            lines = []
            try:
                lines = [l for l in self.app.log.get('1.0', 'end').rstrip().split('\n') if l.strip()][-40:]
            except Exception:
                pass
            yy = by - 4
            for line in reversed(lines):
                item = c.create_text(ax + 2, yy, text=line.strip(), anchor='sw', width=bx - ax - 4, fill=HUD['Amber'] if line.startswith(('  ', 'd20')) is False else '#7FD3FF',
                                     font=self._font(8))
                box = c.bbox(item)
                if box[1] < top + 10:
                    c.delete(item)
                    break
                yy = box[1] - 2

    def _right_mfd(self, x0, y0, x1, y1):
        c, m = self.cv, self.model
        ax, ay, bx, by = self._bezel(x0 + 4, y0 + 4, x1 - 4, y1 - 4, 'TARGET LOCK')
        node = self._node(self.target)
        if node is None:
            c.create_text((ax + bx) / 2, ay + 40, text='NO TARGET', fill=HUD['Dim'], font=self._font(12, True))
            return
        c.create_text(ax, ay + 10, text='%s  %s' % (node['Id'].upper(), node['Kind'].upper() or 'UNKNOWN'), anchor='w', fill=HUD['Amber'], font=self._font(13, True))
        facts = []
        if node['Here']:
            facts.append('You are here.')
        if node['Objective']:
            facts.append('The objective.' + (' Done.' if node['Done'] else ''))
        if node['Visited'] and not node['Here']:
            facts.append('Visited.')
        if node['Loot'] and not node['Looted']:
            facts.append('%d credits of paydata.' % node['Loot'])
        if node['Access'] and node['Here']:
            facts.append('Access level %d.' % node['Access'])
        if not node['Known']:
            facts.append('Unknown. Scan from next to it.')
        c.create_text(ax, ay + 32, text='  '.join(facts), anchor='nw', width=bx - ax, fill=HUD['Text'], font=self._font(9))
        y = ay + 66
        ice = node['Ice']
        if ice:
            color = ICE_RGB[ice['Color']]
            c.create_rectangle(ax, y, bx, y + 108, outline=color)
            c.create_text(ax + 8, y + 12, text='%s  %s' % (ice['Type'].upper(), ice['Name']), anchor='w', fill=color, font=self._font(11, True))
            state = 'UP' if ice['Up'] else ('BROKEN' if ice['Broken'] else 'SLIPPED')
            c.create_text(bx - 8, y + 12, text=state, anchor='e', fill=color if ice['Up'] else '#2EE6A0', font=self._font(9, True))
            c.create_text(ax + 8, y + 32, text='STR', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
            for i in range(10):
                c.create_rectangle(ax + 40 + i * 14, y + 26, ax + 50 + i * 14, y + 38, fill=color if i < ice['Strength'] else '#1A1A1A', outline='')
            c.create_text(ax + 8, y + 50, text='PROTOCOL  %s' % (ice['Protocol'] or '-').upper(), anchor='w', fill=HUD['Dim'], font=self._font(8, True))
            c.create_text(ax + 8, y + 66, text=ice['What'], anchor='nw', width=bx - ax - 16, fill=HUD['Text'], font=self._font(8))
            y += 116
            if ice['Up'] and ice['Odds']:
                c.create_text(ax, y + 6, text='YOUR PROGRAMS AGAINST IT', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
                for i, o in enumerate(ice['Odds'][:4]):
                    edge = run_edge(o['Protocol'], ice['Protocol'])
                    c.create_text(ax + 4, y + 24 + 34 * i, text='%s  STR %d  %s%s' % (o['Program'], o['Strength'], o['Protocol'].upper(), edge), anchor='w',
                                  fill=HUD['Text'], font=self._font(9, True))
                    c.create_text(ax + 16, y + 40 + 34 * i, text=o['Odds'], anchor='w', width=bx - ax - 20, fill=HUD['Amber'], font=self._font(8))
                y += 30 + 34 * len(ice['Odds'][:4])
        c.create_text(ax, y + 6, text='MOVES', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
        y += 18
        actions = node['Actions'] or []
        if not actions:
            c.create_text(ax + 4, y + 10, text='Nothing from here. Get next to it.', anchor='w', fill='#5FA08F', font=self._font(9))
        for i, act in enumerate(actions[:7]):
            tag = 'act-%d' % i
            hot = act['Kind'] == 'final'
            c.create_rectangle(ax, y, bx, y + 30, fill='#353B41', outline='#FF4040' if hot else '#4A5259', width=2 if hot else 1, tags=tag)
            c.create_text(ax + 8, y + 15, text=act['Label'], anchor='w', width=bx - ax - 12, fill='#E9D3A2', font=self._font(8, True), tags=tag)
            c.tag_bind(tag, '<Button-1>', lambda e, a=act: self._do(a['Command'], a['Confirm']))
            y += 34
            if y > by - 34:
                break

    def _spells(self, x0, y0, x1, y1):
        """SH2: the Mage's own strip, when the mage is yours to play and your Decker is in the net: a card a spell (click
        to cast), her burnout as a bar."""
        c, m = self.cv, self.model
        g = m['Mage']
        c.create_rectangle(x0, y0, x1, y1, fill=HUD['Bezel'], outline='#000000')
        c.create_line(x0, y0 + 2, x1, y0 + 2, fill=HUD['Bezel2'], width=3)
        c.create_text(x0 + 18, y0 + 16, text='THE MAGE - %s - SPELLS' % ('YOU' if g['You'] else g['Name'].upper()), anchor='w', fill='#C9A8FF', font=self._font(9, True))
        bx = x0 + 330
        c.create_text(bx, y0 + 16, text='BURNOUT', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
        for i in range(g['Max']):
            on = i < g['Burnout']
            c.create_rectangle(bx + 70 + i * 16, y0 + 9, bx + 82 + i * 16, y0 + 23, fill=('#FF4040' if g['Burnout'] >= g['Max'] - 2 else '#C9A8FF') if on else '#1A1424', outline='')
        spells = g['Spells'] or [{'Label': 'No spell can be cast here now.', 'Command': '', 'Confirm': ''}]
        n = max(4, len(spells))
        sw = (x1 - x0 - 36) / float(n)
        for i, sp in enumerate(spells[:8]):
            sx, sy = x0 + 18 + i * sw, y0 + 34
            tag = 'spell-%d' % i
            c.create_rectangle(sx + 4, sy, sx + sw - 4, y1 - 12, fill='#120B1C', outline='#C9A8FF' if sp['Command'] else '#3A2E4A', width=2, tags=tag)
            name, _, rest = sp['Label'].partition(': ')
            c.create_text(sx + 12, sy + 12, text=(sp['Command'].split()[0].upper() if sp['Command'] else ''), anchor='w', fill='#C9A8FF', font=self._font(10, True), tags=tag)
            c.create_text(sx + 12, sy + 30, text=rest or name, anchor='nw', width=sw - 24, fill=HUD['Text'], font=self._font(8), tags=tag)
            if sp['Command']:
                c.tag_bind(tag, '<Button-1>', lambda e, a=sp: self._do(a['Command'], a['Confirm']))

    def _weapons(self, x0, y0, x1, y1):
        """The programs as a mech's weapon groups: a slot each, its key, its recycle bar."""
        c, m = self.cv, self.model
        if m.get('Mage'):
            return self._spells(x0, y0, x1, y1)
        c.create_rectangle(x0, y0, x1, y1, fill=HUD['Bezel'], outline='#000000')
        c.create_line(x0, y0 + 2, x1, y0 + 2, fill=HUD['Bezel2'], width=3)
        c.create_text(x0 + 18, y0 + 16, text='CYBERDECK - PROGRAMS', anchor='w', fill=HUD['Amber'], font=self._font(9, True))
        general = [g for g in m['General'] if g['Command'] in ('jackout', 'wait', 'abort')]
        gx = x1 - 18
        for g in general:
            tag = 'gen-%s' % g['Command']
            wdt = 150
            c.create_rectangle(gx - wdt, y0 + 6, gx, y0 + 26, fill='#353B41', outline='#FF4040' if g['Kind'] == 'final' else '#4A5259', tags=tag)
            c.create_text(gx - wdt / 2, y0 + 16, text=g['Label'][:22], fill='#E9D3A2', font=self._font(8, True), tags=tag)
            c.tag_bind(tag, '<Button-1>', lambda e, a=g: self._do(a['Command'], a['Confirm']))
            gx -= wdt + 8
        deck = m['Deck']
        slots = max(4, len(deck))
        sw = (x1 - x0 - 36) / float(slots)
        node = self._node(self.target)
        for i in range(slots):
            sx = x0 + 18 + i * sw
            sy = y0 + 34
            if i >= len(deck):
                c.create_rectangle(sx + 4, sy, sx + sw - 4, y1 - 12, fill='#0B1012', outline='#22292E', dash=(3, 3))
                c.create_text(sx + sw / 2, (sy + y1 - 12) / 2, text='EMPTY SLOT', fill='#3A444B', font=self._font(8, True))
                continue
            p = deck[i]
            usable = bool(node and any(a['Command'] == 'run %s %s' % (p['Id'], node['Id']) for a in node['Actions'])) or bool(p['Self']) \
                or (p['Category'] == 'Scanner' and any(g['Command'] == 'scan' for g in m['General']))
            tag = 'slot-%d' % i
            edge = HUD['Amber'] if usable else ('#FF4040' if p['Cooling'] else '#3E6D60')
            c.create_rectangle(sx + 4, sy, sx + sw - 4, y1 - 12, fill='#071412' if usable else '#0A0E10', outline=edge, width=2, tags=tag)
            c.create_text(sx + 12, sy + 12, text='%d' % (i + 1), anchor='w', fill='#000000', font=self._font(9, True), tags=tag)
            c.create_rectangle(sx + 8, sy + 4, sx + 22, sy + 20, fill=edge, outline='', tags=tag)
            c.create_text(sx + 16, sy + 12, text='%d' % (i + 1), fill='#000000', font=self._font(9, True), tags=tag)
            c.create_text(sx + 30, sy + 12, text=p['Name'].upper(), anchor='w', fill=HUD['Text'] if usable else HUD['Dim'], font=self._font(10, True), tags=tag)
            c.create_text(sx + 12, sy + 34, text='%s   STR %d   %s' % (p['Category'].upper(), p['Strength'], p['Protocol'].upper()), anchor='w',
                          fill=HUD['Dim'], font=self._font(8, True), tags=tag)
            c.create_text(sx + 12, sy + 52, text=p['Description'][:60], anchor='nw', width=sw - 24, fill='#5FA08F', font=self._font(8), tags=tag)
            bar_y = y1 - 26
            c.create_rectangle(sx + 12, bar_y, sx + sw - 12, bar_y + 8, fill='#16201E', outline='', tags=tag)
            if p['Cooling']:
                share = max(0.05, 1 - min(1.0, p['Cooling'] / 6.0))
                c.create_rectangle(sx + 12, bar_y, sx + 12 + (sw - 24) * share, bar_y + 8, fill='#FF4040', outline='', tags=tag)
                c.create_text(sx + sw - 12, bar_y - 8, text='RECYCLE %d' % p['Cooling'], anchor='e', fill='#FF4040', font=self._font(8, True), tags=tag)
            else:
                c.create_rectangle(sx + 12, bar_y, sx + sw - 12, bar_y + 8, fill='#2EE6A0' if usable else '#1E5A4C', outline='', tags=tag)
            c.tag_bind(tag, '<Button-1>', lambda e, prog=p: self._fire(prog))

    def _radar(self, x, y, r):
        """Top right: the whole system as blips, and a sweep."""
        c, m = self.cv, self.model
        cx, cy = self.w - r - 26, y
        c.create_oval(cx - r, cy - r + 6, cx + r, cy + r - 6, fill='#020C0A', outline=HUD['Line'], width=2)
        c.create_oval(cx - r / 2, cy - r / 2 + 3, cx + r / 2, cy + r / 2 - 3, outline='#0D3A30')
        if not m['Nodes']:
            return
        xs = [n['Grid'][0] for n in m['Nodes']]
        ys = [n['Grid'][1] for n in m['Nodes']]
        span = max(max(xs) - min(xs), max(ys) - min(ys), 1)
        for n in m['Nodes']:
            bx = cx + ((n['Grid'][0] - (max(xs) + min(xs)) / 2.0) / span) * (r * 1.4)
            by = cy + ((n['Grid'][1] - (max(ys) + min(ys)) / 2.0) / span) * (r * 1.0)
            color = HUD['Amber'] if n['Here'] else (ICE_RGB[n['Ice']['Color']] if n['Ice'] and n['Ice']['Up'] else ('#2EE6A0' if n['Known'] else '#34424C'))
            c.create_rectangle(bx - 3, by - 3, bx + 3, by + 3, fill=color, outline='')
            if m['Hunter'] and m['Hunter']['At'] == n['Id']:
                c.create_oval(bx - 6, by - 6, bx + 6, by + 6, outline=HUD['Red'], width=2, tags='blink')
        c.create_line(cx, cy, cx + r, cy, fill='#2EE6A0', width=2, tags='radar-sweep')
        self._radar_at = (cx, cy, r)

    def _handshake(self, view):
        """The handshake as a code panel over the view: the slots, digit keys, and the guesses with pegs."""
        c, hand = self.cv, self.model['Handshake']
        x0, y0, x1, y1 = view
        pw, ph = 600, 140 + 28 * max(2, len(hand['Rows']))
        px, py = (x0 + x1 - pw) / 2.0, y1 - ph - 52                       # low in the view, under the nodes' heads
        c.create_rectangle(px, py, px + pw, py + ph, fill='#050B0E', outline=HUD['Cyan'], width=2)
        c.create_text(px + 16, py + 16, text='HANDSHAKE  %s vs %s on %s' % (hand['Program'], hand['Ice'], hand['Node']),
                      anchor='w', fill=HUD['Cyan'], font=self._font(11, True))
        c.create_text(px + pw - 16, py + 34, text={'digits': 'NUMBER LOCK', 'colours': 'COLOUR LOCK', 'glyphs': 'GLYPH LOCK'}[hand['Skin']],
                      anchor='e', fill=HUD['Dim'], font=self._font(8, True))
        c.create_text(px + pw - 16, py + 16, text='%d of %d guesses left' % (hand['Left'], hand['Max']), anchor='e', fill=HUD['Amber'], font=self._font(10, True))
        sy = py + 46
        for i in range(hand['Length']):                                   # the code slots: known digits gold, typed amber
            sx = px + 20 + i * 52
            known = hand['Known'][i] if i < len(hand['Known']) else '.'
            typed = self.typed[i] if i < len(self.typed) else ''
            c.create_rectangle(sx, sy, sx + 44, sy + 44, fill='#0B1A1E', outline=HUD['Gold'] if known != '.' else (HUD['Amber'] if typed else HUD['Line']), width=2)
            if typed or known != '.':
                self._glyph(sx + 22, sy + 22, 15, typed or known, hand['Skin'])
            else:
                c.create_text(sx + 22, sy + 22, text='_', fill=HUD['Dim'], font=self._font(20, True))
        kx = px + 40 + hand['Length'] * 52
        for d in range(1, hand['Symbols'] + 1):                           # the digit keys
            tag = 'digit-%d' % d
            bx = kx + ((d - 1) % 3) * 44
            by = sy + ((d - 1) // 3) * 24 - 2
            c.create_rectangle(bx, by, bx + 40, by + 22, fill='#1A2226' if hand['Skin'] != 'digits' else '#D5DADF', outline='#8C9399', tags=tag)
            self._glyph(bx + 20, by + 11, 8, str(d), hand['Skin'], tag, dark=True)
            c.tag_bind(tag, '<Button-1>', lambda e, s=str(d): self._digit(s))
        for i, (word, fn) in enumerate((('CLEAR', self._clear_typed), ('SEND', self._send_guess))):
            tag = 'hs-%s' % word
            bx, by = kx + 140, sy - 2 + 24 * i
            c.create_rectangle(bx, by, bx + 70, by + 22, fill=HUD['Amber'] if word == 'SEND' else '#353B41', outline='#4A5259', tags=tag)
            c.create_text(bx + 35, by + 11, text=word, fill='#0A0F0C' if word == 'SEND' else '#E9D3A2', font=self._font(9, True), tags=tag)
            c.tag_bind(tag, '<Button-1>', lambda e, f=fn: f())
        ry = sy + 64
        c.create_text(px + 20, ry, text='GUESSES    filled peg: right symbol, right place    hollow: right symbol, wrong place', anchor='w', fill=HUD['Dim'], font=self._font(8))
        for j, row in enumerate(hand['Rows']):
            yy = ry + 18 + 28 * j
            for i, digit in enumerate(row['Guess']):
                self._glyph(px + 40 + i * 30, yy + 8, 10, digit, hand['Skin'])
            pegx = px + 60 + hand['Length'] * 30
            for p in range(hand['Length']):
                filled = p < row['Placed']
                hollow = row['Placed'] <= p < row['Placed'] + row['Present']
                c.create_oval(pegx + p * 18, yy + 1, pegx + p * 18 + 13, yy + 14, fill=HUD['Amber'] if filled else '', outline=HUD['Amber'] if (filled or hollow) else '#2A3A40', width=2)

    # ------------------------------------------------------------------ the other puzzles (owner 00:29 "graphical puzzles... mouse driven")

    def _send(self, command):
        if self.model and self.model.get('Board') and command.split()[0] in ('rot', 'pick', 'tune', 'probe', 'flag', 'hint', 'abort'):
            self.app.send(command)

    def _button(self, x, y, w, h, text, command, fill='#353B41', ink='#E9D3A2'):
        c = self.cv
        tag = 'pz-%s' % command.replace(' ', '_').replace('+', 'up').replace('-', 'dn')
        c.create_rectangle(x, y, x + w, y + h, fill=fill, outline='#000000', tags=tag)
        c.create_text(x + w / 2.0, y + h / 2.0, text=text, fill=ink, font=self._font(9, True), tags=tag)
        c.tag_bind(tag, '<Button-1>', lambda e, cmd=command: self._send(cmd))

    def _board(self, view):
        """A puzzle panel over the view, drawn by kind; every cell is a click."""
        c, b = self.cv, self.model['Board']
        x0, y0, x1, y1 = view
        pw, ph = min(640, x1 - x0 - 20), min(430, y1 - y0 - 20)
        px, py = (x0 + x1 - pw) / 2.0, (y0 + y1 - ph) / 2.0
        ink = {'circuit': ICE_RGB['barrier'], 'breach': ICE_RGB['sentry'], 'wave': ICE_RGB['tracer'], 'mines': ICE_RGB['attack']}.get(b['Kind'], HUD['Cyan'])
        c.create_rectangle(px, py, px + pw, py + ph, fill='#050B0E', outline=ink, width=2)
        c.create_text(px + 16, py + 16, text='%s  %s vs %s on %s' % (b['Kind'].upper() if b['Kind'] != 'mines' else 'MINEFIELD', b['Program'], b['Ice'], b['Node']),
                      anchor='w', fill=ink, font=self._font(11, True))
        c.create_text(px + pw - 16, py + 16, text='%d of %d moves left' % (b['Left'], b['Max']), anchor='e', fill=HUD['Amber'], font=self._font(10, True))
        area = (px + 16, py + 36, px + pw - 170, py + ph - 40)
        getattr(self, '_draw_' + b['Kind'])(b, area, ink)
        bx = px + pw - 150
        c.create_text(bx, py + 50, text={'circuit': 'Click a tile to turn it. Light the conduit from the source (left) to the sink (right).',
                                         'breach': 'Click a code in the lit line: row, then column, then row. Get the target into the buffer in order.',
                                         'wave': 'Nudge the dials until your wave (amber) lies on the tracer (cyan).',
                                         'mines': 'Left-click probes a cell (the number counts the kill-switches touching it). Right-click flags. Clear a lane from the left edge to the right.'}[b['Kind']],
                      anchor='nw', width=136, fill=HUD['Dim'], font=self._font(8))
        if int(b.get('Hints', 0)) > 0:
            self._button(bx, py + ph - 100, 130, 24, 'HINT (%d)' % int(b['Hints']), 'hint', fill=HUD['Gold'], ink='#14181B')
        self._button(bx, py + ph - 68, 130, 24, 'ABORT', 'abort', fill='#5C1010', ink='#FFFFFF')
        c.create_text(px + 16, py + ph - 18, text=b['Title'], anchor='w', fill=HUD['Text'], font=self._font(8), width=pw - 40)

    def _cells(self, area, rows, cols):
        ax0, ay0, ax1, ay1 = area
        size = int(min((ax1 - ax0) / cols, (ay1 - ay0) / rows))
        ox = ax0 + ((ax1 - ax0) - size * cols) / 2.0
        oy = ay0 + ((ay1 - ay0) - size * rows) / 2.0
        return size, ox, oy

    def _draw_circuit(self, b, area, ink):
        c = self.cv
        n = b['Size']
        size, ox, oy = self._cells(area, n, n)
        lit = {tuple(x) for x in b.get('Lit', [])}
        for r in range(n):
            for col in range(n):
                x, y = ox + col * size, oy + r * size
                tile = b['Grid'][r][col]
                tag = 'pz-rot-%d-%d' % (r, col)
                c.create_rectangle(x + 2, y + 2, x + size - 2, y + size - 2, fill='#0B1A1E', outline=HUD['Gold'] if tile.get('Locked') else '#22343A', width=2, tags=tag)
                cx, cy, half = x + size / 2.0, y + size / 2.0, size / 2.0 - 3
                pipe = HUD['Cyan'] if (r, col) in lit else '#3A4A50'
                for d in tile['Open']:
                    dx, dy = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}[d]
                    c.create_line(cx, cy, cx + dx * half, cy + dy * half, fill=pipe, width=max(3, size // 7), capstyle='round', tags=tag)
                c.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=pipe, outline='', tags=tag)
                if not tile.get('Locked'):
                    c.tag_bind(tag, '<Button-1>', lambda e, rr=r, cc=col: self._send('rot %d %d' % (rr, cc)))
        sy = oy + b['Source'] * size + size / 2.0
        c.create_polygon(ox - 14, sy - 8, ox - 2, sy, ox - 14, sy + 8, fill=HUD['Amber'], outline='')
        ky = oy + b['Sink'] * size + size / 2.0
        kx = ox + n * size
        c.create_rectangle(kx + 2, ky - 8, kx + 14, ky + 8, fill=ink, outline='')

    def _draw_breach(self, b, area, ink):
        c = self.cv
        n = b['Size']
        ax0, ay0, ax1, ay1 = area
        size, ox, oy = self._cells((ax0, ay0 + 44, ax1, ay1), n, n)
        axis, index = b['Line']
        picked = [list(x) for x in b['Picked']]
        glow = [list(x) for x in b.get('Glow', [])]
        c.create_text(ax0, ay0 + 8, text='TARGET', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
        c.create_text(ax0, ay0 + 28, text='BUFFER', anchor='w', fill=HUD['Dim'], font=self._font(8, True))
        for i, code in enumerate(b['Target']):
            c.create_text(ax0 + 70 + i * 40, ay0 + 8, text=code, fill=ink, font=self._font(11, True))
        for i, code in enumerate(b['Buffer']):
            c.create_text(ax0 + 70 + i * 40, ay0 + 28, text=code, fill=HUD['Amber'], font=self._font(11, True))
        for i in range(len(b['Buffer']), len(b['Buffer']) + b['Left']):
            c.create_rectangle(ax0 + 56 + i * 40, ay0 + 20, ax0 + 84 + i * 40, ay0 + 36, outline='#2A3A40')
        for r in range(n):
            for col in range(n):
                x, y = ox + col * size, oy + r * size
                live = (axis == 'row' and r == index) or (axis == 'col' and col == index)
                taken = [r, col] in picked
                tag = 'pz-pick-%d-%d' % (r, col)
                fill = '#3A2A00' if live and not taken else '#0B1A1E'
                c.create_rectangle(x + 2, y + 2, x + size - 2, y + size - 2, fill=fill, outline=HUD['Gold'] if [r, col] in glow else (ink if live else '#22343A'),
                                   width=3 if [r, col] in glow else 1, tags=tag)
                c.create_text(x + size / 2.0, y + size / 2.0, text='[ ]' if taken else b['Grid'][r][col],
                              fill='#2A3A40' if taken else (HUD['Amber'] if live else HUD['Dim']), font=self._font(max(9, size // 4), True), tags=tag)
                if live and not taken:
                    c.tag_bind(tag, '<Button-1>', lambda e, rr=r, cc=col: self._send('pick %d %d' % (rr, cc)))

    def _draw_wave(self, b, area, ink):
        c = self.cv
        ax0, ay0, ax1, ay1 = area
        mid, span = (ay0 + ay1 - 70) / 2.0, (ay1 - ay0 - 90) / 2.0
        c.create_rectangle(ax0, ay0, ax1, ay1 - 70, fill='#020608', outline='#22343A')
        for k in range(1, 8):
            gx = ax0 + (ax1 - ax0) * k / 8.0
            c.create_line(gx, ay0, gx, ay1 - 70, fill='#0E2228')
        c.create_line(ax0, mid, ax1, mid, fill='#0E2228')
        for wave, colour, width in ((b['Target'], ink, 3), (b['Mine'], HUD['Amber'], 2)):
            pts = []
            for k in range(0, 121):
                t = k / 120.0
                yy = mid - math.sin(t * math.pi * 2 * (wave['f'] / 2.0) + wave['p'] * math.pi / 4) * span * wave['a'] / 5.0
                pts += [ax0 + t * (ax1 - ax0), yy]
            c.create_line(*pts, fill=colour, width=width, smooth=True)
        c.create_text(ax1 - 8, ay0 + 12, text='OVERLAP %d%%' % int(b.get('Overlap', 0)), anchor='e', fill=HUD['Gold'], font=self._font(10, True))
        locked = b.get('Locked', [])
        for i, (key, word) in enumerate((('f', 'FREQ'), ('a', 'AMP'), ('p', 'PHASE'))):
            x = ax0 + i * ((ax1 - ax0) / 3.0)
            y = ay1 - 58
            c.create_text(x + 10, y + 8, text='%s %d%s' % (word, b['Mine'][key], '  LOCKED' if key in locked else ''), anchor='w',
                          fill=HUD['Gold'] if key in locked else HUD['Text'], font=self._font(9, True))
            if key not in locked:
                self._button(x + 10, y + 22, 44, 24, '-', 'tune %s -' % key)
                self._button(x + 60, y + 22, 44, 24, '+', 'tune %s +' % key)

    def _draw_mines(self, b, area, ink):
        c = self.cv
        size, ox, oy = self._cells(area, b['Rows'], b['Cols'])
        opened = {tuple(x) for x in b['Open']}
        flags = {tuple(x) for x in b['Flags']}
        hit = {tuple(x) for x in b.get('Hit', [])}
        near = b.get('Near', {})
        tints = ['#4E8C7C', '#28E0FF', '#2EE6A0', '#FFD34D', '#FF8A2A', '#FF4040', '#FF2BD6', '#B04CFF', '#FFFFFF']
        for r in range(b['Rows']):
            for col in range(b['Cols']):
                x, y = ox + col * size, oy + r * size
                tag = 'pz-probe-%d-%d' % (r, col)
                if (r, col) in opened:
                    c.create_rectangle(x + 1, y + 1, x + size - 1, y + size - 1, fill='#0E2A2A', outline='#1E6B5A', tags=tag)
                    k = int(near.get('%d,%d' % (r, col), 0))
                    if k:
                        c.create_text(x + size / 2.0, y + size / 2.0, text=str(k), fill=tints[k], font=self._font(max(9, size // 3), True), tags=tag)
                    continue
                c.create_rectangle(x + 1, y + 1, x + size - 1, y + size - 1, fill='#1A2226', outline='#3A4A50', tags=tag)
                c.create_line(x + 2, y + size - 2, x + 2, y + 2, x + size - 2, y + 2, fill='#4A5A60', tags=tag)
                if (r, col) in hit:
                    c.create_oval(x + size * 0.25, y + size * 0.25, x + size * 0.75, y + size * 0.75, fill=ink, outline='#FFFFFF', tags=tag)
                elif (r, col) in flags:
                    c.create_polygon(x + size * 0.35, y + size * 0.2, x + size * 0.75, y + size * 0.35, x + size * 0.35, y + size * 0.5,
                                     fill=HUD['Amber'], outline='', tags=tag)
                    c.create_line(x + size * 0.35, y + size * 0.2, x + size * 0.35, y + size * 0.8, fill=HUD['Amber'], width=2, tags=tag)
                c.tag_bind(tag, '<Button-1>', lambda e, rr=r, cc=col: self._send('probe %d %d' % (rr, cc)))
                c.tag_bind(tag, '<Button-3>', lambda e, rr=r, cc=col: self._send('flag %d %d' % (rr, cc)))
        c.create_line(ox - 6, oy, ox - 6, oy + size * b['Rows'], fill=HUD['Amber'], width=3)
        c.create_line(ox + size * b['Cols'] + 6, oy, ox + size * b['Cols'] + 6, oy + size * b['Rows'], fill=ink, width=3)

    def _glyph(self, x, y, r, digit, skin, tag='', dark=False):
        """One symbol of a handshake, by its skin: a digit, a colour, or a shape (the code underneath is the same digits)."""
        c = self.cv
        tags = (tag, 'hsg') if tag else ('hsg',)
        i = max(0, int(digit) - 1)
        if skin == 'digits':
            c.create_text(x, y, text=digit, fill='#000000' if dark else HUD['Amber'], font=self._font(max(9, int(r * 1.3)), True), tags=tags)
            return
        color = SKIN_COLOURS[i % len(SKIN_COLOURS)]
        if skin == 'colours':
            c.create_oval(x - r, y - r, x + r, y + r, fill=color, outline='#FFFFFF', tags=tags)
            return
        shape = SKIN_NAMES['glyphs'][i % 9]
        ink = HUD['Cyan']
        if shape == 'triangle':
            c.create_polygon(x, y - r, x - r, y + r * 0.8, x + r, y + r * 0.8, fill='', outline=ink, width=2, tags=tags)
        elif shape == 'circle':
            c.create_oval(x - r, y - r, x + r, y + r, fill='', outline=ink, width=2, tags=tags)
        elif shape == 'square':
            c.create_rectangle(x - r * 0.85, y - r * 0.85, x + r * 0.85, y + r * 0.85, fill='', outline=ink, width=2, tags=tags)
        elif shape == 'diamond':
            c.create_polygon(x, y - r, x + r, y, x, y + r, x - r, y, fill='', outline=ink, width=2, tags=tags)
        elif shape == 'star':
            pts = []
            for k in range(10):
                a = -math.pi / 2 + k * math.pi / 5
                rr = r if k % 2 == 0 else r * 0.45
                pts += [x + math.cos(a) * rr, y + math.sin(a) * rr]
            c.create_polygon(*pts, fill='', outline=ink, width=2, tags=tags)
        elif shape == 'cross':
            c.create_line(x - r, y, x + r, y, fill=ink, width=3, tags=tags)
            c.create_line(x, y - r, x, y + r, fill=ink, width=3, tags=tags)
        else:
            c.create_text(x, y, text=digit, fill=ink, font=self._font(max(9, int(r * 1.3)), True), tags=tags)

    def _clear_typed(self):
        self.typed = ''
        self.draw()

    # ------------------------------------------------------------------ the animation (palette cycling, the old way)

    def _tick(self):
        if not self.alive():
            return
        try:
            self._animate()
        except Exception:
            pass
        self.job = self.app.root.after(FRAME_MS, self._tick)

    def _animate(self):
        c, m = self.cv, self.model
        self.phase += 1
        p = self.phase
        if m is None:
            return
        alarm = m['Alarm'] / float(max(1, m['AlarmMax']))
        cycle = ALARM_CYCLE if alarm >= 0.8 else CYCLE
        for a, b in m['Links']:                                      # packets slide along each link
            pa, pb = self.screen.get(a), self.screen.get(b)
            if not pa or not pb:
                continue
            for i in range(4):
                t = ((p * 0.012) + i / 4.0 + (hash(a + b) % 7) / 7.0) % 1.0
                x, y = pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t
                c.coords('pk-%s-%s-%d' % (a, b, i), x - 3, y - 2, x + 3, y + 2)
                c.itemconfigure('pk-%s-%s-%d' % (a, b, i), fill=cycle[(p // 2 + i * 2) % len(cycle)])
        c.itemconfigure('glow', outline=cycle[(p // 2) % len(cycle)])
        c.itemconfigure('blink', state='normal' if (p // 8) % 2 == 0 else 'hidden')
        c.itemconfigure('lock', dashoffset=p % 10)
        c.itemconfigure('me-ring', outline=('#FFB000', '#FFD060', '#FFE9A0', '#FFD060')[(p // 3) % 4])
        c.itemconfigure('icewall', outline=('#FF8A2A', '#FFA85A', '#FFC890', '#FFA85A')[(p // 4) % 4])
        c.itemconfigure('aura', outline=('#B04CFF', '#7A2CC0', '#4A1880', '#7A2CC0')[(p // 5) % 4])
        c.itemconfigure('objective', outline=('#FFD34D', '#FFF0A0', '#FFD34D', '#C9A020')[(p // 4) % 4])
        bob = math.sin(p / 6.0) * 3
        c.move('me', 0, bob - getattr(self, '_bob', 0))
        self._bob = bob
        for node_id, (x, ey, k) in getattr(self, '_beam', {}).items():          # the sentry's beam sweeps the floor
            a = math.sin(p / 10.0) * 0.9
            fx, fy = x + math.sin(a) * 70 * k, ey + 100 * k
            c.coords('beam-%s' % node_id, x, ey, fx - 18 * k, fy, fx + 18 * k, fy)
        for node_id, (x, y, k, count) in getattr(self, '_blades', {}).items():  # attack blades turn
            for i in range(count):
                a = p / 12.0 + i * 2 * math.pi / count
                bx, by = x + math.cos(a) * 40 * k, y - 40 * k + math.sin(a) * 15 * k
                c.coords('blade-%s-%d' % (node_id, i), bx, by - 10 * k, bx + 5 * k, by, bx - 5 * k, by)
        for node_id, (x, y, k, count) in getattr(self, '_tracers', {}).items():  # tracers orbit
            for i in range(count):
                a = p / 8.0 + i * 2 * math.pi / count
                tx, ty = x + math.cos(a) * 34 * k, y - 60 * k + math.sin(a) * 12 * k
                c.coords('tr-%s-%d' % (node_id, i), tx - 3, ty - 3, tx + 3, ty + 3)
        if getattr(self, '_radar_at', None):
            cx, cy, r = self._radar_at
            a = p / 10.0
            c.coords('radar-sweep', cx, cy, cx + math.cos(a) * r, cy + math.sin(a) * (r - 6))
        c.delete('float')
        keep = []
        for f in self.floats:                                        # the outcome rises and fades
            f[4] += 1
            if f[4] < 40:
                keep.append(f)
                c.create_text(f[0], f[1] - f[4] * 1.4, text=f[2], fill=f[3], font=self._font(14 if f[4] < 30 else 12, True), tags='float')
        self.floats = keep

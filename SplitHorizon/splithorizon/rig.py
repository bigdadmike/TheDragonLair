"""rig.py - THE RIG: one look for the whole game (owner 2026-11-26 09:33: "we need to move towards a consistent theme, like
our models Fallout, and Wasteland... I want this to be a AAA circa 1990s"; 09:37: four hours approved).

The window is the cockpit of your deck: gunmetal plates with rivets, amber phosphor glass, cyan for the net, magenta for
danger. Everything the window draws comes from here, so it is one material:
  PALETTE        the colours (one table; the deck tier only shifts the accent)
  fonts          two bundled OFL fonts, loaded privately on Windows (no install): Share Tech Mono for the controls and
                 VT323 for the phosphor text. Anywhere they are missing the window falls back to the old monospace list.
  dpi_aware()    asks Windows for the real pixels (1920x1080 stays 1920x1080 at 125% scaling; text is scaled by DPI).
  plate()        a riveted, bevelled gunmetal plate as a PhotoImage, in five states (up, hover, down, main, off).
  RigScrollbar   a scrollbar drawn in the same metal (a drop-in for tk.Scrollbar: command=, .set()).
  Button         a plate with its text on it: hover lights it, a press sinks it, select() holds it down.
No new dependencies: PhotoImages are built in memory as PPM data, the way brushed() already did."""
import os
import random

PALETTE = {
    'Back': '#0B0C0D',         # behind everything
    'Gun': '#23272B',          # the frame's metal
    'GunHi': '#4A5259',        # its lit edge
    'GunLo': '#0E1012',        # its shadow edge
    'Rivet': '#8A939B',
    'Glass': '#0A0F0C',        # a CRT's glass (the console, the panels)
    'Well': '#070908',         # a recess (the YOUR MOVE strip, entry lines)
    'Phosphor': '#FFC56A',     # amber text on the glass
    'PhosphorDim': '#A07C45',
    'Label': '#E9D3A2',        # text engraved on metal
    'LabelDim': '#7F7462',
    'Cyan': '#43E3FF',         # the net
    'Magenta': '#FF3FA4',      # danger, the main choice
    'Green': '#7DFF8A',        # ok, money in
    'Red': '#FF4D4D',          # alarm
    'Line': '#3A3326',         # rules on the glass
}

# The window's own colour keys, in the rig's colours (window.palette() starts from these)
COLORS = {'Back': PALETTE['Back'], 'Panel': PALETTE['Glass'], 'Text': PALETTE['Phosphor'], 'Dim': PALETTE['PhosphorDim'],
          'Accent': PALETTE['Magenta'], 'Accent2': PALETTE['Cyan'], 'Line': PALETTE['Line'], 'Alarm': PALETTE['Red'], 'Money': '#FFD35A'}
TIER_ACCENT = {1: PALETTE['Magenta'], 2: '#FF8A2A', 3: '#B98CFF'}       # the deck tier shifts the accent only

UI_FONT, CRT_FONT = 'Share Tech Mono', 'VT323'
FONT_FILES = ('ShareTechMono-Regular.ttf', 'VT323-Regular.ttf')


def fonts_folder(data_folder):
    return os.path.join(data_folder, 'fonts')


def register_fonts(data_folder):
    """Loads the bundled fonts for this process only (Windows: AddFontResourceEx, FR_PRIVATE). Call before the first Tk
    font is made. Returns how many were loaded; 0 off Windows (there a user can install them, or the fallbacks serve)."""
    if os.name != 'nt':
        return 0
    try:
        import ctypes
        loaded = 0
        for name in FONT_FILES:
            path = os.path.join(fonts_folder(data_folder), name)
            if os.path.isfile(path):
                loaded += int(ctypes.windll.gdi32.AddFontResourceExW(path, 0x10, 0) > 0)
        return loaded
    except Exception:
        return 0


def dpi_aware():
    """Real pixels on a scaled Windows screen (owner 09:27: Colton's 1920x1080 at 125%). Call before tk.Tk(). Returns True
    when Windows agreed."""
    if os.name != 'nt':
        return False
    try:
        import ctypes
        try:
            return ctypes.windll.shcore.SetProcessDpiAwareness(1) == 0        # system DPI aware
        except Exception:
            return bool(ctypes.windll.user32.SetProcessDPIAware())
    except Exception:
        return False


# ---------------------------------------------------------------- metal, as pictures

def _rgb(hex_):
    hex_ = hex_.lstrip('#')
    return tuple(int(hex_[i:i + 2], 16) for i in (0, 2, 4))


def _ppm(tk, master, width, height, pixel):
    """A PhotoImage from pixel(x, y) -> (r, g, b)."""
    out = bytearray()
    for y in range(height):
        for x in range(width):
            out += bytes(max(0, min(255, int(c))) for c in pixel(x, y))
    return tk.PhotoImage(master=master, data=b'P6 %d %d 255\n' % (width, height) + bytes(out))


STATES = ('up', 'hover', 'down', 'main', 'off', 'lit')


def plate(tk, master, width, height, state='up', seed=1):
    """A riveted gunmetal plate: brushed grain, a lit top-left edge, a dark bottom-right edge, a rivet in each corner when
    there is room, and a magenta (main) or amber (lit, selected) rim. Built a row at a time, so a wide one is quick."""
    r = random.Random(seed * 7919 + width * 31 + height)
    base = {'up': (52, 57, 62), 'hover': (70, 77, 84), 'down': (34, 37, 41), 'main': (58, 50, 58), 'off': (36, 38, 40), 'lit': (66, 58, 42)}[state]
    hi, lo = (_rgb(PALETTE['GunHi']), _rgb(PALETTE['GunLo'])) if state != 'down' else (_rgb(PALETTE['GunLo']), _rgb(PALETTE['GunHi']))
    rim = {'main': _rgb(PALETTE['Magenta']), 'lit': _rgb(PALETTE['Phosphor'])}.get(state)
    px = lambda c: bytes(max(0, min(255, int(v))) for v in c)
    mix = lambda a, b: tuple((x + y) // 2 for x, y in zip(a, b))
    rivet_rows = {}
    if height >= 22 and width >= 40:
        for cy in (5, height - 6):
            for dy in (-2, -1, 0, 1, 2):
                rivet_rows.setdefault(cy + dy, []).append(dy)
    out = bytearray()
    for y in range(height):
        if rim and (y < 2 or y >= height - 2):
            out += px(rim) * width
            continue
        if y == 0:
            out += px(hi) * width
            continue
        if y == height - 1:
            out += px(lo) * width
            continue
        t = y / max(1, height - 1)
        lift = 14 * (1 - t) - 10 * t + r.randint(-7, 7)
        unit = b''.join(px(tuple(c + lift + ((k * 13 + y * 7) % 5 - 2) for c in base)) for k in range(5))
        inner = width - 4
        body = bytearray((unit * (inner // 5 + 1))[:inner * 3])
        if y == 1:
            body = bytearray(px(mix(hi, base)) * inner)
        if y == height - 2:
            body = bytearray(px(mix(lo, base)) * inner)
        if y in rivet_rows and 1 < y < height - 2:
            for cx in (5 - 2, width - 6 - 2):
                for dy in rivet_rows[y]:
                    for dx in (-2, -1, 0, 1, 2):
                        d = dx * dx + dy * dy
                        if d > 4:
                            continue
                        colour = ((150, 158, 165) if dx + dy < 0 else (90, 96, 102)) if d <= 2 else (20, 22, 24)
                        i = (cx + dx) * 3
                        if 0 <= i < len(body) - 2:
                            body[i:i + 3] = px(colour)
        left = px(rim) * 2 if rim else px(hi) + px(mix(hi, base))
        right = px(rim) * 2 if rim else px(mix(lo, base)) + px(lo)
        out += left + body + right
    return tk.PhotoImage(master=master, data=b'P6 %d %d 255\n' % (width, height) + bytes(out))


def strip(tk, master, width, height, seed=3):
    """A long gunmetal bar (the ribbon, the caption strips, the console bar): horizontal grain, a lit top edge."""
    r = random.Random(seed)
    base = _rgb(PALETTE['Gun'])
    rows = []
    for y in range(height):
        t = y / max(1, height - 1)
        lift = 22 * (1 - t) ** 2 - 12 * t + r.randint(-4, 4)
        if y == 0:
            lift = 40
        if y == height - 1:
            lift = -30
        rows.append(bytes(max(0, min(255, int(c + lift))) for c in base))
    out = bytearray()
    for y in range(height):
        out += rows[y] * width
    return tk.PhotoImage(master=master, data=b'P6 %d %d 255\n' % (width, height) + bytes(out))


class Kit:
    """The rig's pictures for one Tk root, cached (a PhotoImage must be kept or Tk forgets it)."""

    def __init__(self, tk, root):
        self.tk, self.root, self.cache = tk, root, {}

    def plate(self, width, height, state='up'):
        width = max(8, (int(width) + 7) // 8 * 8)            # to the next 8 pixels: fewer pictures to make
        key = ('plate', int(width), int(height), state)
        if key not in self.cache:
            self.cache[key] = plate(self.tk, self.root, int(width), int(height), state)
        return self.cache[key]

    def strip(self, width, height, seed=3):
        key = ('strip', int(width), int(height), seed)
        if key not in self.cache:
            self.cache[key] = strip(self.tk, self.root, int(width), int(height), seed)
        return self.cache[key]


# ---------------------------------------------------------------- controls

def make_button(app, parent, text, command, main=False, font=None, width=None, height=None, anchor='center', image=None):
    """A plate with its text: hover lights it, a press sinks it, .select(True) holds it lit. It is a tk.Label (cheap; the
    tests click it with <Button-1> as before)."""
    tk = app.tk
    import tkinter.font as tkfont
    font = font or app.font(11, True)
    try:
        measured = tkfont.Font(root=app.root, font=font).measure(text)
        line = tkfont.Font(root=app.root, font=font).metrics('linespace')
    except Exception:
        measured, line = 9 * len(text), 16
    w = int(width or measured + 30 + (26 if image is not None else 0))
    h = int(height or line + 14)
    kit = app.kit
    base = 'main' if main else 'up'
    widget = tk.Label(parent, text=text, image=kit.plate(w, h, base), compound='center', fg=PALETTE['Label'], bg=parent['bg'], font=font,
                      bd=0, highlightthickness=0, cursor='hand2', padx=0, pady=0, anchor=anchor)
    widget.rig = {'w': w, 'h': h, 'base': base, 'selected': False, 'icon': image}
    if image is not None:
        widget.configure(compound='center')

    def look(state):
        widget.configure(image=kit.plate(w, h, state), fg=PALETTE['Phosphor'] if state in ('hover', 'lit') else (PALETTE['LabelDim'] if state == 'off' else PALETTE['Label']))

    def rest():
        look('lit' if widget.rig['selected'] else base)

    def select(on=True):
        widget.rig['selected'] = bool(on)
        rest()
    widget.select = select
    widget.bind('<Enter>', lambda *e: look('hover'))
    widget.bind('<Leave>', lambda *e: rest())
    widget.bind('<ButtonPress-1>', lambda *e: look('down'), add='+')
    widget.bind('<ButtonRelease-1>', lambda *e: rest(), add='+')
    # a click is a click only with its event: Tk can call a recycled command name bare (Python reuses the id a dead
    # lambda's name was built from), and that must never press a plate nobody touched
    widget.bind('<Button-1>', lambda *e: e and (getattr(app, 'sfx', lambda *a: None)(), command()), add='+')
    return widget


class RigScrollbar:
    """A scrollbar in the rig's metal, made on a Canvas: give it command= like tk.Scrollbar and hand its .set to the
    widget's yscrollcommand. Drag the thumb, click the trough to page, the wheel works on the widget as before."""

    def __init__(self, tk, master, command=None, orient='vertical', width=16, bg=None):
        self.cv = tk.Canvas(master, width=width, highlightthickness=0, bd=0, bg=bg or PALETTE['GunLo'], cursor='hand2')
        self.command, self.first, self.last, self.width = command, 0.0, 1.0, width
        self.cv.bind('<Configure>', lambda e: self._draw())
        self.cv.bind('<ButtonPress-1>', self._press)
        self.cv.bind('<B1-Motion>', self._drag)
        self._grab = None

    # tk.Scrollbar's API, as far as the window uses it
    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self._draw()

    def pack(self, **kw):
        self.cv.pack(**kw)

    def pack_forget(self):
        self.cv.pack_forget()

    def grid(self, **kw):
        self.cv.grid(**kw)

    def winfo_ismapped(self):
        return self.cv.winfo_ismapped()

    def configure(self, **kw):
        if 'command' in kw:
            self.command = kw.pop('command')
        if kw:
            self.cv.configure(**kw)

    config = configure

    def _draw(self):
        cv = self.cv
        cv.delete('all')
        h, w = max(1, cv.winfo_height()), self.width
        cv.create_rectangle(0, 0, w, h, fill=PALETTE['GunLo'], outline='')
        cv.create_line(w // 2, 4, w // 2, h - 4, fill='#1C2024')
        if self.last - self.first >= 0.999:
            return
        top, bottom = int(self.first * h), max(int(self.first * h) + 18, int(self.last * h))
        cv.create_rectangle(2, top + 1, w - 2, bottom - 1, fill='#3F464C', outline=PALETTE['GunHi'])
        cv.create_line(3, bottom - 2, w - 3, bottom - 2, fill=PALETTE['GunLo'])
        mid = (top + bottom) // 2
        for dy in (-4, 0, 4):
            cv.create_line(5, mid + dy, w - 5, mid + dy, fill=PALETTE['Rivet'])

    def _press(self, event):
        h = max(1, self.cv.winfo_height())
        at = event.y / h
        if self.first <= at <= self.last:
            self._grab = at - self.first
        else:
            self._grab = None
            if self.command:
                self.command('scroll', -1 if at < self.first else 1, 'pages')

    def _drag(self, event):
        if self._grab is None or not self.command:
            return
        h = max(1, self.cv.winfo_height())
        self.command('moveto', max(0.0, min(1.0, event.y / h - self._grab)))


# ---------------------------------------------------------------- bays: screens inside the frame

def make_bay(app, title, on_close=None, card=0):
    def _back_to_the_line():
        """A screen closed: with none left over the frame, the keyboard goes back to the command line."""
        try:
            if not [b for b in getattr(app, 'bays', []) if b.winfo_exists()] and getattr(app, 'entry', None) is not None and app.entry.winfo_exists():
                app.entry.focus_set()
        except Exception:
            pass

    """A screen that opens INSIDE the rig's frame, over the console and the deck panel (owner 09:33: one frame, like
    Fallout), with a riveted title rail and a close plate; Esc closes it. It answers the Toplevel calls the views make
    (title, geometry, minsize, protocol, transient), so a view does not care which it got. Settings 'separate_windows'
    (or no frame yet) gives a real window instead."""
    tk = app.tk
    area = getattr(app, 'main_area', None)
    if area is None or app.settings.get('separate_windows') is True or not area.winfo_exists():
        return tk.Toplevel(app.root)

    class Bay(tk.Frame):
        def __init__(self):
            tk.Frame.__init__(self, area.master, bg=PALETTE['Back'], highlightthickness=2, highlightbackground=PALETTE['GunHi'])
            self._close = on_close
            rail = tk.Canvas(self, height=26, highlightthickness=0, bd=0, bg=PALETTE['Gun'])
            rail.pack(fill='x', side='top')
            rail.create_image(0, 0, anchor='nw', image=app.kit.strip(2600, 26, 13))
            self._title = rail.create_text(12, 13, anchor='w', text=title, fill=PALETTE['Label'], font=app.font(10, True))
            self._rail = rail
            close = make_button(app, rail, ' CLOSE  [Esc] ', self.close_bay, font=app.font(9, True), height=20)
            rail.bind('<Configure>', lambda e: rail.coords(self._close_item, e.width - 4, 3))
            self._close_item = rail.create_window(2000, 3, anchor='ne', window=close)
            if card:                                   # a card: centred near the top, its own height (the night card)
                self.place(in_=area, relx=0.5, y=0, anchor='n', width=card)
            else:
                self.place(in_=area, x=0, y=0, relwidth=1, relheight=1)
            self.lift()
            getattr(app, 'sfx', lambda *a: None)('panel')
            getattr(app, '_hide_tip', lambda: None)()     # a tooltip from the screen underneath does not float over this one
            if not card and title not in ('CONVERSATION', 'PREVIOUSLY ON SPLIT HORIZON'):
                getattr(app, 'announce_screen', lambda t: None)(title)   # the reader follows the screen on top (owner 13:23)
            self._slide(0)
            app.bays = [b for b in getattr(app, 'bays', []) if b.winfo_exists()] + [self]
            self.bind('<Destroy>', lambda e: e.widget is self and app.root.after_idle(_back_to_the_line))   # typing works again at once
            app.root.bind('<Escape>', getattr(app, '_escape', None) or (lambda e: app.close_top_bay()))

        def _slide(self, step):
            """Slides down into the frame over a few frames (a 90s screen transition), then sits flush."""
            steps = 6
            if step >= steps or not self.winfo_exists():
                try:
                    self.place_configure(y=40 if card else 0)
                except Exception:
                    pass
                return
            drop = int(-area.winfo_height() * (1 - (step + 1) / float(steps)) ** 2 * 0.25) + (40 if card else 0)
            try:
                self.place_configure(y=drop)
                app.root.after(16, lambda: self._slide(step + 1))
            except Exception:
                pass

        # the Toplevel calls a view makes
        def title(self, text=None):
            if text:
                self._rail.itemconfigure(self._title, text=text.replace(' - Split Horizon', ''))

        def geometry(self, *a):
            return ''

        def minsize(self, *a):
            return None

        def transient(self, *a):
            return None

        def attributes(self, *a, **k):
            return None

        def protocol(self, name=None, func=None):
            if name == 'WM_DELETE_WINDOW' and func is not None:
                self._close = func

        def focus_force(self):
            try:
                tk.Frame.focus_set(self)
            except Exception:
                pass

        def close_bay(self):
            if self._close is not None:
                self._close()
            else:
                self.destroy()

    return Bay()


def ttk_style(root, family):
    """The ttk widgets (notebook tabs, combo boxes) in the rig's colours: the 'clam' theme takes colours everywhere."""
    try:
        from tkinter import ttk
        style = ttk.Style(root)
        style.theme_use('clam')
        P = PALETTE
        style.configure('.', background=P['Gun'], foreground=P['Label'], fieldbackground=P['Well'], bordercolor=P['GunLo'],
                        lightcolor=P['GunHi'], darkcolor=P['GunLo'], troughcolor=P['GunLo'], arrowcolor=P['Phosphor'], font=(family, 10))
        style.configure('TNotebook', background=P['Back'], borderwidth=0)
        style.configure('TNotebook.Tab', background=P['Gun'], foreground=P['Label'], padding=(14, 6), font=(family, 10, 'bold'))
        style.map('TNotebook.Tab', background=[('selected', '#3A3326')], foreground=[('selected', P['Phosphor'])])
        style.configure('TCombobox', fieldbackground=P['Well'], background=P['Gun'], foreground=P['Phosphor'], arrowcolor=P['Phosphor'])
        style.map('TCombobox', fieldbackground=[('readonly', P['Well'])], foreground=[('readonly', P['Phosphor'])])
        root.option_add('*TCombobox*Listbox.background', P['Well'])
        root.option_add('*TCombobox*Listbox.foreground', P['Phosphor'])
        root.option_add('*TCombobox*Listbox.selectBackground', '#3A3326')
        style.configure('TScrollbar', background=P['Gun'], troughcolor=P['GunLo'], arrowcolor=P['Phosphor'])
        style.configure('TSpinbox', fieldbackground=P['Well'], foreground=P['Phosphor'])
        return True
    except Exception:
        return False


def window_icon(tk, root):
    """The window's own icon (no Tk feather in the taskbar): a magenta sun sinking under a cyan horizon on black glass,
    the splash in 32 pixels. Kept on root so it is not collected."""
    size = 32
    img = tk.PhotoImage(master=root, width=size, height=size)
    rows = []
    for y in range(size):
        row = []
        for x in range(size):
            colour = '#0B0C0D'
            dx, dy = x - 15.5, y - 19
            if dx * dx + dy * dy <= 12 * 12 and y <= 19:
                colour = '#FF3FA4' if (y % 4 != 3 or y < 10) else '#0B0C0D'    # the sun, cut by the old scanlines
            if y in (20, 21):
                colour = '#43E3FF'                                              # the horizon
            if y > 21 and (x + y) % 6 == 0:
                colour = '#1E6A7A'                                              # the grid below it
            if x in (0, size - 1) or y in (0, size - 1):
                colour = '#4A5259'                                              # the rim
            row.append(colour)
        rows.append('{' + ' '.join(row) + '}')
    img.put(' '.join(rows))
    root._rig_icon = img
    try:
        root.iconphoto(True, img)
    except Exception:
        pass
    return img


def scroll_frame(app, parent, bg):
    """A frame inside a canvas that scrolls when it is taller than the screen it sits on (a 1366 x 768 laptop): the rig's
    scrollbar shows only then, and the wheel scrolls while the mouse is over it. Returns the frame to fill."""
    tk = app.tk
    holder = tk.Frame(parent, bg=bg)
    holder.pack(fill='both', expand=True)
    cv = tk.Canvas(holder, bg=bg, highlightthickness=0, bd=0)
    bar = RigScrollbar(tk, holder, command=cv.yview)
    cv.configure(yscrollcommand=bar.set)
    cv.pack(side='left', fill='both', expand=True)
    inner = tk.Frame(cv, bg=bg)
    item = cv.create_window(0, 0, window=inner, anchor='nw')
    shown = {'on': False}

    def fit(event=None):
        cv.itemconfigure(item, width=max(1, cv.winfo_width()))
        cv.configure(scrollregion=(0, 0, cv.winfo_width(), inner.winfo_reqheight()))
        need = inner.winfo_reqheight() > cv.winfo_height() > 1
        if need != shown['on']:
            shown['on'] = need
            if need:
                bar.pack(side='right', fill='y', before=cv)
            else:
                bar.pack_forget()
                cv.yview_moveto(0)
    inner.bind('<Configure>', fit)
    cv.bind('<Configure>', fit)

    def wheel(event):
        try:
            alive = cv.winfo_exists()
        except Exception:
            alive = False
        if not alive:                                  # closed under the mouse: the wheel is everyone's again
            for s_ in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
                try:
                    app.root.unbind_all(s_)
                except Exception:
                    pass
            return
        if shown['on']:
            step = -3 if getattr(event, 'num', 0) == 4 or getattr(event, 'delta', 0) > 0 else 3
            cv.yview_scroll(step, 'units')
    for widget in (cv, inner):
        widget.bind('<Enter>', lambda e: [cv.bind_all(s_, wheel) for s_ in ('<MouseWheel>', '<Button-4>', '<Button-5>')])
        widget.bind('<Leave>', lambda e: [cv.unbind_all(s_) for s_ in ('<MouseWheel>', '<Button-4>', '<Button-5>')])
    inner.scroller = (cv, bar)
    return inner
